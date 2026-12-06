# Implemented HTTP endpoints

In the local Compose profile, Nginx exposes the application at `http://127.0.0.1:8080`.

| Method and path | Behavior |
|---|---|
| `GET /health/live` | Returns `{"status":"ok"}` when the API process responds. |
| `GET /health/ready` | Returns `{"status":"ready"}` when the database installation record, Redis and LiteLLM are reachable. Returns 503 when a dependency is not ready. |
| `POST /api/v1/diagnostics/mock` | Sends a fixed, non-streaming request through LiteLLM to its isolated deterministic upstream. Accepts no model configuration or prompt from the caller. |
| `GET /api/v1/tenants` | Lists tenants and the caller's membership role. Requires an access token. |
| `GET /api/v1/tenants/{tenant_id}/projects` | Lists projects visible to the caller. Tenant owners and admins can read all projects in their tenant. Members and viewers need project membership. Unknown and inaccessible tenants return the same 404. |
| `GET /api/v1/tenants/{tenant_id}/models` | Lists model deployments for members of the specified tenant. Returns non-secret deployment metadata only. Missing credentials return 401. Unknown and inaccessible tenants return the same 404. |
| `POST /api/v1/tenants/{tenant_id}/jobs` | Accepts the workflow input and a required `Idempotency-Key`. Returns 202 with the run ID and current state. The same caller, key and input return the same job. A changed input returns 409. |
| `GET /api/v1/tenants/{tenant_id}/jobs` | Lists the caller's latest 20 jobs, with active jobs first. |
| `GET /api/v1/tenants/{tenant_id}/jobs/{job_id}` | Returns the caller's job state: `queued`, `running`, `succeeded`, `failed`, `interrupted` or `cancelled`. Use the same ID with the completed-run endpoint to read the result. |
| `POST /api/v1/tenants/{tenant_id}/jobs/{job_id}/cancel` | Cancels the caller's queued job and returns 200 with its state. Repeating a successful cancellation returns the same state. Jobs that have started return 409. Missing jobs and jobs owned by another caller or tenant return 404. |
| `POST /api/v1/tenants/{tenant_id}/mock-runs` | Accepts `{"task":"...", "model":"mock"}` (1–2,000 task characters). The default model is mock. Select `"ollama"` for an enabled tenant deployment that matches the configured local gateway model. Owners, admins and members can run the synchronous Planner → Executor → Reviewer graph when the tenant has an enabled mock deployment. Returns 201 with the run ID and ordered, versioned steps. A tenant without an enabled mock deployment with declared limits receives 409. An optional `classification` can raise the tenant’s data classification. Context or output limits can return 422 and a data-policy block returns 403. |
| `GET /api/v1/tenants/{tenant_id}/mock-runs` | Lists up to 10 most recent completed runs for the authenticated caller. |
| `GET /api/v1/tenants/{tenant_id}/mock-runs/{run_id}` | Returns a completed run to its original caller while they remain a tenant member. Missing and inaccessible runs return 404. |
| `GET /api/v1/tenants/{tenant_id}/mock-runs/{run_id}/attempts` | Lists the original caller's ordered route decisions, including failed and skipped attempts. For a failed workflow, the response header `X-Aether-Run-Id` provides the ID. Other users and tenants receive 404. |
| `GET /api/v1/tenants/{tenant_id}/audit` | Returns the 100 most recent tenant-scoped access events to owners and admins. Other callers receive 404. |
| `GET /api/v1/me` | Returns the authenticated access-token subject. Missing or invalid tokens return 401. If the configured JWKS service is unavailable, it returns 503. |

The identity endpoint verifies a configured issuer, audience and RS256 signature. The development Keycloak realm exposes discovery and signing keys on port 8081. Browser login uses the `aether-web` public client with Authorization Code and S256 PKCE. The client adds the `aether-api` audience to its access token. Run status, Agent, provider and tenant and project administration endpoints are not available yet.
