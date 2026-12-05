import json
from collections.abc import Iterator
from time import time
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, generate_private_key
from fastapi.testclient import TestClient
from pydantic import AnyHttpUrl, SecretStr

from app.main import create_app
from app.settings import Settings

ISSUER = "http://identity.test/auth/realms/aether"
JWKS_URL = f"{ISSUER}/protocol/openid-connect/certs"


@pytest.fixture(scope="module")
def signing_key() -> RSAPrivateKey:
    return generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def identity_client(signing_key: RSAPrivateKey) -> Iterator[TestClient]:
    public_key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key()))
    public_key.update({"kid": "test", "alg": "RS256", "use": "sig"})

    def jwks(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == JWKS_URL
        return httpx.Response(200, json={"keys": [public_key]})

    settings = Settings(
        database_url=SecretStr("postgresql+asyncpg://localhost/test"),
        redis_url=SecretStr("redis://localhost"),
        gateway_url=AnyHttpUrl("http://gateway.test"),
        gateway_key=SecretStr("unit-test-key"),
        oidc_issuer=AnyHttpUrl(ISSUER),
        oidc_jwks_url=AnyHttpUrl(JWKS_URL),
    )
    with TestClient(create_app(settings, identity_transport=httpx.MockTransport(jwks))) as client:
        yield client


def signed_token(key: RSAPrivateKey, **changes: Any) -> str:
    now = int(time())
    claims = {
        "iss": ISSUER,
        "aud": "aether-api",
        "sub": "example-subject",
        "iat": now - 20,
        "exp": now + 300,
        "typ": "Bearer",
    }
    return jwt.encode(claims | changes, key, algorithm="RS256", headers={"kid": "test"})


def test_identity_validates_signature_and_claims(
    identity_client: TestClient, signing_key: RSAPrivateKey
) -> None:
    token = signed_token(signing_key)
    response = identity_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"subject": "example-subject"}


def test_identity_rejects_missing_token(identity_client: TestClient) -> None:
    assert identity_client.get("/api/v1/me").status_code == 401


@pytest.mark.parametrize(
    "changes",
    [{"aud": ["another-api"]}, {"iss": "https://wrong.test"}, {"exp": 1}, {"typ": "ID"}],
)
def test_identity_rejects_invalid_claim(
    identity_client: TestClient, signing_key: RSAPrivateKey, changes: dict[str, Any]
) -> None:
    token = signed_token(signing_key, **changes)
    response = identity_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_identity_rejects_wrong_signature(identity_client: TestClient) -> None:
    other_key = generate_private_key(public_exponent=65537, key_size=2048)
    token = signed_token(other_key)
    response = identity_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
