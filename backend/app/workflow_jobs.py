"""Durable queue storage shared by the API and the background worker."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.tenants import access_scope
from app.workflows import WorkflowInput

JobStatus = Literal["queued", "running", "succeeded", "failed", "interrupted", "cancelled"]
JOB_FIELDS = "id, status, detail, created_at"


class Job(BaseModel):
    id: UUID
    status: JobStatus
    detail: str | None
    created_at: datetime


async def submit_job(
    engine: AsyncEngine, subject: str, tenant_id: UUID, key: str, payload: WorkflowInput
) -> Job | None:
    params = {"id": uuid4(), "tenant": tenant_id, "actor": subject, "key": key,
              "payload": payload.model_dump_json()}
    async with access_scope(engine, subject, tenant_id) as connection:
        inserted = await connection.execute(text(f"""
            INSERT INTO workflow_jobs (id, tenant_id, actor_subject, key, payload)
            VALUES (:id, :tenant, :actor, :key, CAST(:payload AS jsonb))
            ON CONFLICT (tenant_id, actor_subject, key) DO NOTHING
            RETURNING {JOB_FIELDS}
        """), params)
        row = inserted.mappings().one_or_none()
        if row is not None:
            return Job.model_validate(row)
        existing = await connection.execute(text(f"""
            SELECT {JOB_FIELDS}, payload = CAST(:payload AS jsonb) AS matches
            FROM workflow_jobs WHERE tenant_id = :tenant AND actor_subject = :actor AND key = :key
        """), params)
        row = existing.mappings().one()
        return Job.model_validate(row) if row["matches"] else None


async def list_jobs(
    engine: AsyncEngine, subject: str, tenant_id: UUID, job_id: UUID | None = None
) -> list[Job]:
    condition = "AND id = :id" if job_id is not None else ""
    async with access_scope(engine, subject, tenant_id) as connection:
        rows = await connection.execute(text(f"""
            SELECT {JOB_FIELDS} FROM workflow_jobs WHERE tenant_id = :tenant
            AND actor_subject = :actor {condition}
            ORDER BY (status IN ('queued', 'running')) DESC, created_at DESC, id DESC LIMIT 20
        """), {"tenant": tenant_id, "actor": subject, "id": job_id})
        return [Job.model_validate(row) for row in rows.mappings()]

async def cancel_queued_job(
    engine: AsyncEngine, subject: str, tenant_id: UUID, job_id: UUID,
) -> Job | None:
    params = {"tenant": tenant_id, "actor": subject, "id": job_id}
    async with access_scope(engine, subject, tenant_id) as connection:
        result = await connection.execute(text(f"""
            UPDATE workflow_jobs SET status = 'cancelled'
            WHERE tenant_id = :tenant AND actor_subject = :actor AND id = :id
            AND status = 'queued'
            RETURNING {JOB_FIELDS}
        """), params)
        row = result.mappings().one_or_none()
        if row is None:
            # Read the committed state after losing a claim or retrying a cancellation.
            result = await connection.execute(text(f"""
                SELECT {JOB_FIELDS} FROM workflow_jobs
                WHERE tenant_id = :tenant AND actor_subject = :actor AND id = :id
            """), params)
            row = result.mappings().one_or_none()
        return Job.model_validate(row) if row is not None else None
