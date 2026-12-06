import hashlib
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.tenants import access_scope


class Submission(BaseModel):
    run_id: UUID
    request_digest: str
    failure_status: int | None = None
    failure_detail: str | None = None
    claimed: bool = False


async def reserve_submission(
    engine: AsyncEngine, subject: str, tenant_id: UUID, key: str, data: bytes, run_id: UUID
) -> Submission:
    digest = hashlib.sha256(data).hexdigest()
    params = {
        "tenant_id": tenant_id, "subject": subject, "key": key, "digest": digest, "run_id": run_id,
    }
    async with access_scope(engine, subject, tenant_id) as connection:
        inserted = await connection.scalar(text("""
            INSERT INTO workflow_submissions (tenant_id, actor_subject, key, request_digest, run_id)
            VALUES (:tenant_id, :subject, :key, :digest, :run_id)
            ON CONFLICT (tenant_id, actor_subject, key) DO NOTHING
            RETURNING run_id
        """), params)
        if inserted is not None:
            return Submission(run_id=run_id, request_digest=digest, claimed=True)
        # A separate statement gets a fresh PostgreSQL READ COMMITTED snapshot
        # after the competing insert has committed.
        existing = await connection.execute(text("""
            SELECT run_id, request_digest, failure_status, failure_detail
            FROM workflow_submissions WHERE tenant_id = :tenant_id
            AND actor_subject = :subject AND key = :key
        """), params)
        return Submission.model_validate(existing.mappings().one())


def matches_request(submission: Submission, data: bytes) -> bool:
    return submission.request_digest == hashlib.sha256(data).hexdigest()


async def record_submission_failure(
    engine: AsyncEngine, subject: str, tenant_id: UUID, run_id: UUID, status: int, detail: str
) -> None:
    async with access_scope(engine, subject, tenant_id) as connection:
        await connection.execute(text("""
            UPDATE workflow_submissions SET failure_status = :status, failure_detail = :detail
            WHERE tenant_id = :tenant_id AND actor_subject = :subject AND run_id = :run_id
        """), {"tenant_id": tenant_id, "subject": subject, "run_id": run_id,
               "status": status, "detail": detail})
