from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.routing import Classification, LocalRoute
from app.tenants import access_scope


class ModelDeployment(BaseModel):
    id: UUID
    name: str
    provider_kind: Literal["mock", "ollama"]
    model_name: str
    gateway_alias: Literal["aether-mock", "aether-mock-backup", "aether-ollama"]
    enabled: bool
    context_tokens: int | None = None
    max_output_tokens: int | None = None
    max_classification: Classification | None = None

    def local_route(self, configured_ollama: str | None) -> LocalRoute | None:
        alias = self.gateway_alias
        if (
            not self.enabled
            or (alias == "aether-ollama" and (
                self.provider_kind != "ollama" or self.model_name != configured_ollama
            ))
            or (alias != "aether-ollama" and self.provider_kind != "mock")
            or self.context_tokens is None or self.max_output_tokens is None
            or self.max_classification is None
        ):
            return None
        return LocalRoute(alias, self.context_tokens, self.max_output_tokens, self.max_classification)


async def visible_model_deployments(
    engine: AsyncEngine, subject: str, tenant_id: UUID
) -> list[ModelDeployment] | None:
    async with access_scope(engine, subject, tenant_id) as connection:
        visible = await connection.scalar(
            text("SELECT 1 FROM tenants WHERE id = :tenant_id"),
            {"tenant_id": tenant_id},
        )
        if visible is None:
            return None
        result = await connection.execute(
            text("""
                SELECT id, name, provider_kind, model_name, gateway_alias, enabled,
                       context_tokens, max_output_tokens, max_classification
                FROM model_deployments
                WHERE tenant_id = :tenant_id
                ORDER BY name, id
            """),
            {"tenant_id": tenant_id},
        )
        return [ModelDeployment.model_validate(row) for row in result.mappings()]
