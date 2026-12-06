from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine


class TenantAccess(BaseModel):
    id: UUID
    name: str
    role: Literal["owner", "admin", "member", "viewer"]


class ProjectAccess(BaseModel):
    id: UUID
    name: str


class AccessAudit(BaseModel):
    id: UUID
    occurred_at: datetime
    actor_subject: str
    action: str
    outcome: Literal["allowed", "denied"]


async def record_access(
    connection: AsyncConnection,
    subject: str,
    action: Literal["tenant.list", "project.list"],
    outcome: Literal["allowed", "denied"],
    tenant_id: UUID | None = None,
) -> None:
    await connection.execute(
        text("INSERT INTO access_audit (actor_subject, tenant_id, action, outcome) "
             "VALUES (:subject, :tenant_id, :action, :outcome)"),
        {"subject": subject, "tenant_id": tenant_id, "action": action, "outcome": outcome},
    )


@asynccontextmanager
async def access_scope(
    engine: AsyncEngine, subject: str, tenant_id: UUID | None = None
) -> AsyncIterator[AsyncConnection]:
    async with engine.begin() as connection:
        await connection.execute(
            text("SELECT set_config('aether.subject', :subject, true), "
                 "set_config('aether.tenant_id', :tenant_id, true)"),
            {"subject": subject, "tenant_id": str(tenant_id) if tenant_id else ""},
        )
        yield connection


async def visible_tenants(engine: AsyncEngine, subject: str) -> list[TenantAccess]:
    async with access_scope(engine, subject) as connection:
        records = await connection.execute(text(
            "SELECT t.id, t.name, m.role FROM tenants t "
            "JOIN tenant_memberships m ON t.id = m.tenant_id "
            "WHERE m.subject = :subject ORDER BY t.name, t.id"
        ), {"subject": subject})
        await record_access(connection, subject, "tenant.list", "allowed")
        return [TenantAccess.model_validate(row) for row in records.mappings()]


async def visible_projects(
    engine: AsyncEngine, subject: str, tenant_id: UUID
) -> list[ProjectAccess] | None:
    async with access_scope(engine, subject, tenant_id) as connection:
        # An invisible tenant and an unknown ID both return 404.
        membership = await connection.execute(text(
            "SELECT 1 FROM tenant_memberships WHERE tenant_id = :tenant_id AND subject = :subject"
        ), {"tenant_id": tenant_id, "subject": subject})
        if membership.scalar_one_or_none() is None:
            await record_access(connection, subject, "project.list", "denied")
            return None
        records = await connection.execute(text(
            "SELECT id, name FROM projects WHERE tenant_id = :tenant_id ORDER BY name, id"
        ), {"tenant_id": tenant_id})
        await record_access(connection, subject, "project.list", "allowed", tenant_id)
        return [ProjectAccess.model_validate(row) for row in records.mappings()]


async def visible_audit(
    engine: AsyncEngine, subject: str, tenant_id: UUID
) -> list[AccessAudit] | None:
    async with access_scope(engine, subject, tenant_id) as connection:
        role = await connection.scalar(text(
            "SELECT role FROM tenant_memberships WHERE tenant_id = :tenant_id AND subject = :subject"
        ), {"tenant_id": tenant_id, "subject": subject})
        if role not in ("owner", "admin"):
            return None
        records = await connection.execute(text(
            "SELECT id, occurred_at, actor_subject, action, outcome FROM access_audit "
            "WHERE tenant_id = :tenant_id ORDER BY occurred_at DESC, id DESC LIMIT 100"
        ), {"tenant_id": tenant_id})
        return [AccessAudit.model_validate(row) for row in records.mappings()]
