from collections.abc import Awaitable, Callable
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncEngine

from app.gateway import GatewayTimeout, GatewayUnavailable
from app.model_registry import visible_model_deployments
from app.route_attempts import RoleId, RouteAttempt, log_attempt
from app.routing import LocalRoute, ModelAlias, RouteBlocked, effective_classification
from app.workflows import AgentStep, WorkflowInput, WorkflowRun, run_workflow, workflow_access


async def execute_workflow(
    engine: AsyncEngine, gateway: httpx.AsyncClient, subject: str, tenant_id: UUID,
    run_id: UUID, payload: WorkflowInput, ollama_model: str | None, *,
    steps: list[AgentStep] | None = None,
    mark_dispatch: Callable[[RoleId], Awaitable[None]] | None = None,
    checkpoint: Callable[[list[AgentStep]], Awaitable[None]] | None = None,
) -> WorkflowRun:
    access = await workflow_access(engine, subject, tenant_id)
    if access is None or access.role == "viewer":
        raise HTTPException(403, "Workflow execution is not permitted")
    deployments = await visible_model_deployments(engine, subject, tenant_id)
    routes: dict[ModelAlias, LocalRoute] = {}
    for item in deployments or []:
        route = item.local_route(ollama_model)
        if route is not None:
            if route.alias in routes:
                raise HTTPException(409, "Ambiguous model deployment configuration")
            routes[route.alias] = route
    alias: ModelAlias = "aether-ollama" if payload.model == "ollama" else "aether-mock"
    primary = routes.get(alias)
    if primary is None:
        raise HTTPException(409, "Selected model is not configured for this workspace")
    classification = effective_classification(payload.classification, access.data_classification)

    async def record(attempt: RouteAttempt) -> None:
        await log_attempt(engine, subject, tenant_id, run_id, attempt)

    try:
        return await run_workflow(
            gateway, payload.task, primary=primary,
            reviewer_backup=routes.get("aether-mock-backup") if payload.model == "mock" else None,
            classification=classification, run_id=run_id, record_attempt=record,
            initial_steps=steps, mark_dispatch=mark_dispatch, checkpoint=checkpoint,
        )
    except RouteBlocked as error:
        if error.reason == "data_policy":
            raise HTTPException(403, "No eligible model under the data policy") from None
        raise HTTPException(422, "No eligible model can fit the workflow step") from None
    except GatewayTimeout:
        raise HTTPException(504, "Model gateway timed out") from None
    except GatewayUnavailable:
        raise HTTPException(502, "Model gateway request failed") from None
