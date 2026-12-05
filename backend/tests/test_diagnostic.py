import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import AnyHttpUrl, SecretStr

from app.main import create_app
from app.mock_provider import app as mock_app
from app.settings import Settings


def settings() -> Settings:
    return Settings(
        database_url=SecretStr("postgresql+asyncpg://localhost/test"),
        redis_url=SecretStr("redis://localhost"),
        gateway_url=AnyHttpUrl("http://gateway.test"),
        gateway_key=SecretStr("unit-test-key"),
    )


def test_fixed_model_and_mock_payload() -> None:
    async def gateway(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer unit-test-key"
        body = json.loads(request.content)
        assert body["messages"] == [{"role": "user", "content": "Aether diagnostic"}]
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=mock_app), base_url="http://mock.test"
        ) as mock:
            return await mock.post(request.url.path, json=body)

    with TestClient(create_app(settings(), httpx.MockTransport(gateway))) as client:
        assert client.get("/health/live").json() == {"status": "ok"}
        response = client.post("/api/v1/diagnostics/mock", json={"model": "untrusted"})
        assert response.status_code == 200
        assert response.json() == {"model": "aether-mock", "content": "Aether mock is ready."}


@pytest.mark.parametrize("upstream_status", [401, 429, 500, 200])
def test_diagnostic_sanitizes_upstream_errors(upstream_status: int) -> None:
    def gateway(_: httpx.Request) -> httpx.Response:
        return httpx.Response(upstream_status, json={"error": "private provider details"})

    with TestClient(create_app(settings(), httpx.MockTransport(gateway))) as client:
        response = client.post("/api/v1/diagnostics/mock")
        assert response.status_code == 502
        assert response.json() == {"detail": "Model gateway request failed"}


def test_mock_rejects_unknown_model() -> None:
    response = TestClient(mock_app).post(
        "/v1/chat/completions", json={"model": "other", "messages": [{"role": "user"}]}
    )
    assert response.status_code == 422
