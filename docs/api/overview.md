# Implemented HTTP endpoints

In the local Compose profile, Nginx exposes the application at `http://127.0.0.1:8080`.

| Method and path | Behavior |
|---|---|
| `GET /health/live` | Returns `{"status":"ok"}` when the API process responds. |
| `GET /health/ready` | Returns `{"status":"ready"}` when the database installation record, Redis and LiteLLM are reachable. Returns 503 when a dependency is not ready. |
| `POST /api/v1/diagnostics/mock` | Sends a fixed, non-streaming request through LiteLLM to its isolated deterministic upstream. Accepts no model configuration or prompt from the caller. |
| `GET /api/v1/me` | Returns the authenticated access-token subject. Missing or invalid tokens return 401. If the configured JWKS service is unavailable, it returns 503. |

The identity endpoint verifies a configured issuer, audience and RS256 signature. The development Keycloak realm exposes discovery and signing keys on port 8081. Browser login uses the `aether-web` public client with Authorization Code and S256 PKCE. The client adds the `aether-api` audience to its access token. Run status, Agent, provider and tenant management endpoints are not available yet.
