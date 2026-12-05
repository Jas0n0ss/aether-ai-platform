from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

import httpx
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from app.auth.tokens import IdentityUnavailable, TokenVerifier
from app.settings import Settings


class ChoiceMessage(BaseModel):
    content: Literal["Aether mock is ready."]


class Choice(BaseModel):
    message: ChoiceMessage


class GatewayCompletion(BaseModel):
    choices: list[Choice]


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

    @application.get("/api/v1/me")
    async def current_identity(
        request: Request,
        credentials: Annotated[
            HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
        ],
    ) -> dict[str, str]:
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
        return {"subject": identity.sub}

    @application.post("/api/v1/diagnostics/mock")
    async def mock_diagnostic(request: Request) -> dict[str, Any]:
        try:
            response: httpx.Response = await request.app.state.gateway.post(
                "/v1/chat/completions",
                json={
                    "model": "aether-mock",
                    "messages": [{"role": "user", "content": "Aether diagnostic"}],
                    "max_tokens": 32,
                    "stream": False,
                },
            )
            response.raise_for_status()
            completion = GatewayCompletion.model_validate_json(response.content)
            if not completion.choices:
                raise HTTPException(502, "Model gateway returned no result")
        except httpx.TimeoutException:
            raise HTTPException(504, "Model gateway timed out") from None
        except (httpx.HTTPError, ValidationError):
            raise HTTPException(502, "Model gateway request failed") from None
        return {"model": "aether-mock", "content": completion.choices[0].message.content}

    return application


app = create_app()
