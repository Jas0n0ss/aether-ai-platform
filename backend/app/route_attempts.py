from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.gateway import GatewayFailureReason
from app.routing import BlockReason, ModelAlias
from app.tenants import access_scope

RoleId = Literal["planner", "executor", "reviewer"]
AttemptReason = Literal["completed"] | GatewayFailureReason | BlockReason


class RouteAttempt(BaseModel):
    role_id: RoleId
    role_version: Literal["1"] = "1"
    sequence: Literal[1, 2]
    model_alias: ModelAlias
    outcome: Literal["success", "skipped", "failed"]
    reason: AttemptReason


async def log_attempt(
    engine: AsyncEngine, subject: str, tenant_id: UUID, run_id: UUID, attempt: RouteAttempt
) -> None:
    async with access_scope(engine, subject, tenant_id) as connection:
        await connection.execute(
            text("""
                INSERT INTO route_attempts (
                    tenant_id, run_id, actor_subject, role_id, role_version, sequence,
                    model_alias, outcome, reason
                ) VALUES (
                    :tenant_id, :run_id, :subject, :role_id, :role_version, :sequence,
                    :model_alias, :outcome, :reason
                )
            """),
            {"tenant_id": tenant_id, "run_id": run_id, "subject": subject, **attempt.model_dump()},
        )


async def list_attempts(
    engine: AsyncEngine, subject: str, tenant_id: UUID, run_id: UUID
) -> list[RouteAttempt]:
    async with access_scope(engine, subject, tenant_id) as connection:
        result = await connection.execute(
            text("""
                SELECT role_id, role_version, sequence, model_alias, outcome, reason
                FROM route_attempts WHERE tenant_id = :tenant_id AND run_id = :run_id
                AND actor_subject = :subject
                ORDER BY CASE role_id WHEN 'planner' THEN 1 WHEN 'executor' THEN 2 ELSE 3 END,
                         sequence
            """),
            {"tenant_id": tenant_id, "run_id": run_id, "subject": subject},
        )
        return [RouteAttempt.model_validate(row) for row in result.mappings()]
