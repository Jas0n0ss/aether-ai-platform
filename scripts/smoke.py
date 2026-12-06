import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def request(url, method="GET"):
    with urlopen(Request(url, method=method), timeout=10) as response:
        return response.read()


base = os.environ.get("AETHER_BASE_URL", "http://127.0.0.1:8080")
identity = os.environ.get("AETHER_IDENTITY_URL", "http://127.0.0.1:8081")
assert b"Aether AI Platform" in request(f"{base}/")
assert json.loads(request(f"{base}/health/live")) == {"status": "ok"}
assert json.loads(request(f"{base}/health/ready")) == {"status": "ready"}
assert json.loads(request(f"{base}/api/v1/diagnostics/mock", "POST")) == {
    "model": "aether-mock",
    "content": "Aether mock is ready.",
}
jobs = "/api/v1/tenants/00000000-0000-0000-0000-000000000000/jobs"
for method, path in (
    ("GET", "/api/v1/me"),
    ("GET", jobs),
    ("POST", f"{jobs}/00000000-0000-0000-0000-000000000000/cancel"),
):
    try:
        request(f"{base}{path}", method)
    except HTTPError as error:
        assert error.code == 401 and error.headers["WWW-Authenticate"] == "Bearer"
    else:
        raise AssertionError(f"Unauthenticated request accessed {path}")
metadata = json.loads(
    request(f"{identity}/auth/realms/aether/.well-known/openid-configuration")
)
issuer = f"{identity}/auth/realms/aether"
assert metadata["issuer"] == issuer
jwks_url = f"{issuer}/protocol/openid-connect/certs"
assert metadata["jwks_uri"] == jwks_url
assert any(key.get("alg") == "RS256" for key in json.loads(request(jwks_url))["keys"])
print("PASS: frontend, liveness, readiness, LiteLLM mock, identity and jobs 401, and Keycloak realm discovery")
