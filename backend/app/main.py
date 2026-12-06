from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID, uuid4

import httpx
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from app.auth.tokens import IdentityUnavailable, TokenVerifier
from app.gateway import GatewayTimeout, GatewayUnavailable, complete_chat
from app.model_registry import ModelDeployment, visible_model_deployments
from app.route_attempts import RouteAttempt, list_attempts
from app.settings import Settings
from app.tenants import (
    AccessAudit,
    ProjectAccess,
    TenantAccess,
    visible_audit,
    visible_projects,
    visible_tenants,
)
from app.workflow_execution import execute_workflow
from app.workflow_jobs import Job, cancel_queued_job, list_jobs, submit_job
from app.workflow_submissions import matches_request, record_submission_failure, reserve_submission
from app.workflows import (
    RunSummary,
    WorkflowInput,
    WorkflowRun,
    get_run,
    list_runs,
    save_run,
    workflow_access,
)


def create_app(
    settings: Settings | None = None,
    gateway_transport: httpx.AsyncBaseTransport | None = None,
    identity_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        config = settings or Settings()
        engine = create_async_engine(
            config.database_url.get_secret_value(),
            pool_pre_ping=True,
            connect_args={"timeout": 3, "command_timeout": 3},
        )
        cache: Redis = Redis.from_url(
            config.redis_url.get_secret_value(), socket_connect_timeout=2, socket_timeout=2
        )
        try:
            async with httpx.AsyncClient(
                base_url=str(config.gateway_url),
                headers={"Authorization": f"Bearer {config.gateway_key.get_secret_value()}"},
                timeout=5.0,
                transport=gateway_transport,
                trust_env=False,
            ) as gateway, httpx.AsyncClient(
                timeout=3.0,
                transport=identity_transport,
                trust_env=False,
            ) as identity:
                application.state.verifier = (
                    TokenVerifier(
                        identity,
                        str(config.oidc_jwks_url),
                        str(config.oidc_issuer),
                        config.oidc_audience,
                    )
                    if config.oidc_jwks_url and config.oidc_issuer
                    else None
                )
                application.state.ollama_model = (
                    config.ollama_model.removeprefix("ollama_chat/")
                    if config.ollama_model and config.ollama_model.startswith("ollama_chat/")
                    else None
                )
                application.state.engine = engine
                application.state.cache = cache
                application.state.gateway = gateway
                yield
        finally:
            await cache.aclose()
            await engine.dispose()

    application = FastAPI(title="Aether AI Platform", version="0.1.0", lifespan=lifespan)

    @application.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/health/ready")
    async def ready(request: Request) -> dict[str, str]:
        try:
            async with request.app.state.engine.connect() as connection:
                result = await connection.execute(
                    text("SELECT id FROM platform_installation WHERE id = 1")
                )
                if result.scalar_one_or_none() is None:
                    raise HTTPException(503, "Database migration required")
        except (SQLAlchemyError, OSError, TimeoutError):
            raise HTTPException(503, "Database unavailable") from None

        try:
            if not await request.app.state.cache.ping():
                raise HTTPException(503, "Redis unavailable")
        except (RedisError, OSError, TimeoutError):
            raise HTTPException(503, "Redis unavailable") from None

        try:
            response: httpx.Response = await request.app.state.gateway.get("/health/readiness")
            response.raise_for_status()
        except httpx.HTTPError:
            raise HTTPException(503, "Model gateway unavailable") from None
        return {"status": "ready"}

    async def authenticated_subject(
        request: Request,
        credentials: Annotated[
            HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
        ],
    ) -> str:
        verifier: TokenVerifier | None = request.app.state.verifier
        if credentials is None:
            raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})
        if verifier is None:
            raise HTTPException(503, "Identity provider unavailable")
        try:
            identity = await verifier.verify(credentials.credentials)
        except IdentityUnavailable:
            raise HTTPException(503, "Identity provider unavailable") from None
        except (jwt.PyJWTError, ValidationError):
            raise HTTPException(
                401, "Invalid bearer token", headers={"WWW-Authenticate": "Bearer"}
            ) from None
        return identity.sub

    @application.get("/api/v1/me")
    async def current_identity(
        subject: Annotated[str, Depends(authenticated_subject)],
    ) -> dict[str, str]:
        return {"subject": subject}

    @application.get("/api/v1/tenants")
    async def tenants(
        request: Request, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[TenantAccess]:
        return await visible_tenants(request.app.state.engine, subject)

    @application.get("/api/v1/tenants/{tenant_id}/projects")
    async def projects(
        request: Request, tenant_id: UUID, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[ProjectAccess]:
        records = await visible_projects(request.app.state.engine, subject, tenant_id)
        if records is None:
            raise HTTPException(404, "Tenant not found")
        return records

    @application.get("/api/v1/tenants/{tenant_id}/models")
    async def model_deployments(
        request: Request, tenant_id: UUID, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[ModelDeployment]:
        records = await visible_model_deployments(request.app.state.engine, subject, tenant_id)
        if records is None:
            raise HTTPException(404, "Tenant not found")
        return records

    @application.get("/api/v1/tenants/{tenant_id}/audit")
    async def tenant_audit(
        request: Request, tenant_id: UUID, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[AccessAudit]:
        records = await visible_audit(request.app.state.engine, subject, tenant_id)
        if records is None:
            raise HTTPException(404, "Audit log not found")
        return records

    @application.post("/api/v1/tenants/{tenant_id}/jobs", status_code=202)
    async def queue_workflow(
        request: Request, tenant_id: UUID, payload: WorkflowInput,
        subject: Annotated[str, Depends(authenticated_subject)],
        key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9._:-]{1,128}$")],
    ) -> Job:
        engine = request.app.state.engine
        access = await workflow_access(engine, subject, tenant_id)
        if access is None:
            raise HTTPException(404, "Tenant not found")
        if access.role == "viewer":
            raise HTTPException(403, "Workflow execution is not permitted")
        job = await submit_job(engine, subject, tenant_id, key, payload)
        if job is None:
            raise HTTPException(409, "Idempotency key already used for a different request")
        return job

    @application.get("/api/v1/tenants/{tenant_id}/jobs")
    async def recent_jobs(
        request: Request, tenant_id: UUID, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[Job]:
        engine = request.app.state.engine
        if await workflow_access(engine, subject, tenant_id) is None:
            raise HTTPException(404, "Tenant not found")
        return await list_jobs(engine, subject, tenant_id)

    @application.get("/api/v1/tenants/{tenant_id}/jobs/{job_id}")
    async def job_status(
        request: Request, tenant_id: UUID, job_id: UUID,
        subject: Annotated[str, Depends(authenticated_subject)],
    ) -> Job:
        jobs = await list_jobs(request.app.state.engine, subject, tenant_id, job_id)
        if not jobs:
            raise HTTPException(404, "Workflow job not found")
        return jobs[0]

    @application.post("/api/v1/tenants/{tenant_id}/jobs/{job_id}/cancel")
    async def cancel_job(
        request: Request, tenant_id: UUID, job_id: UUID,
        subject: Annotated[str, Depends(authenticated_subject)],
    ) -> Job:
        job = await cancel_queued_job(request.app.state.engine, subject, tenant_id, job_id)
        if job is None:
            raise HTTPException(404, "Workflow job not found")
        if job.status != "cancelled":
            raise HTTPException(409, "Only queued tasks can be cancelled")
        return job

    @application.post("/api/v1/tenants/{tenant_id}/mock-runs", status_code=201)
    async def start_mock_run(
        request: Request, tenant_id: UUID, payload: WorkflowInput,
        subject: Annotated[str, Depends(authenticated_subject)],
        key: Annotated[
            str | None, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9._:-]{1,128}$"),
        ] = None,
    ) -> WorkflowRun:
        engine = request.app.state.engine
        access = await workflow_access(engine, subject, tenant_id)
        if access is None:
            raise HTTPException(404, "Tenant not found")
        if access.role == "viewer":
            raise HTTPException(403, "Workflow execution is not permitted")

        run_id = uuid4()
        if key is not None:
            # Preserve fingerprints issued before the default mock model was explicit.
            data = payload.model_dump_json(
                exclude={"model"} if payload.model == "mock" else None
            ).encode("utf-8")
            submission = await reserve_submission(engine, subject, tenant_id, key, data, run_id)
            if not submission.claimed:
                if not matches_request(submission, data):
                    raise HTTPException(409, "Idempotency key already used for a different request")
                replay_headers = {"X-Aether-Run-Id": str(submission.run_id)}
                if submission.failure_status is not None:
                    raise HTTPException(
                        submission.failure_status, submission.failure_detail, headers=replay_headers
                    )
                existing = await get_run(engine, subject, tenant_id, submission.run_id)
                if existing is not None:
                    return existing
                raise HTTPException(
                    409, "Workflow submission is already in progress",
                    headers={**replay_headers, "Retry-After": "1"},
                )

        run_headers = {"X-Aether-Run-Id": str(run_id)}

        async def fail(status: int, detail: str) -> HTTPException:
            if key is not None:
                await record_submission_failure(engine, subject, tenant_id, run_id, status, detail)
            return HTTPException(status, detail, headers=run_headers)

        try:
            run = await execute_workflow(
                engine, request.app.state.gateway, subject, tenant_id, run_id, payload,
                request.app.state.ollama_model,
            )
            await save_run(engine, subject, tenant_id, run)
        except HTTPException as error:
            raise await fail(error.status_code, str(error.detail)) from None
        return run

    @application.get("/api/v1/tenants/{tenant_id}/mock-runs")
    async def recent_mock_runs(
        request: Request, tenant_id: UUID, subject: Annotated[str, Depends(authenticated_subject)]
    ) -> list[RunSummary]:
        runs = await list_runs(request.app.state.engine, subject, tenant_id)
        if runs is None:
            raise HTTPException(404, "Tenant not found")
        return runs

    @application.get("/api/v1/tenants/{tenant_id}/mock-runs/{run_id}/attempts")
    async def read_mock_attempts(
        request: Request, tenant_id: UUID, run_id: UUID,
        subject: Annotated[str, Depends(authenticated_subject)],
    ) -> list[RouteAttempt]:
        attempts = await list_attempts(request.app.state.engine, subject, tenant_id, run_id)
        if not attempts:
            raise HTTPException(404, "Workflow attempts not found")
        return attempts

    @application.get("/api/v1/tenants/{tenant_id}/mock-runs/{run_id}")
    async def read_mock_run(
        request: Request, tenant_id: UUID, run_id: UUID,
        subject: Annotated[str, Depends(authenticated_subject)],
    ) -> WorkflowRun:
        run = await get_run(request.app.state.engine, subject, tenant_id, run_id)
        if run is None:
            raise HTTPException(404, "Workflow run not found")
        return run

    @application.post("/api/v1/diagnostics/mock")
    async def mock_diagnostic(request: Request) -> dict[str, str]:
        try:
            reply = await complete_chat(
                request.app.state.gateway, [{"role": "user", "content": "Aether diagnostic"}]
            )
            if reply != "Aether mock is ready.":
                raise GatewayUnavailable
        except GatewayTimeout:
            raise HTTPException(504, "Model gateway timed out") from None
        except GatewayUnavailable:
            raise HTTPException(502, "Model gateway request failed") from None
        return {"model": "aether-mock", "content": reply}

    return application


app = create_app()
