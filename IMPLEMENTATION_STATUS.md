# Implementation status

| Feature | Status | Files and evidence |
|---|---|---|
| Phase 0 assessment | IMPLEMENTED | Repository inventory, risks and stack decisions in IMPLEMENTATION_PLAN.md and ADR 0001. |
| Phase 1 services | TESTED | `make config` and `make up` passed on Docker/Colima ARM64. PostgreSQL, Redis, Keycloak, LiteLLM, mock upstream, Next.js, FastAPI and Nginx started. |
| Migration and readiness | TESTED | `make smoke PYTHON=python3` found Alembic head `0001_platform_installation`, checked readiness and fetched the Keycloak discovery document. The first startup failed because SQLAlchemy asyncio lacked greenlet. Added the asyncio extra, regenerated the lock files and reran startup. |
| Diagnostics through browser and gateway | TESTED | HTTP smoke returned the deterministic mock completion. Playwright clicked **Run mock request** and displayed **Aether mock is ready.** |
| Local quality checks | TESTED | Frontend type check and production build passed. Ruff, mypy, and all 13 backend tests passed in Python 3.12. A mock transport fixture was corrected to use the asynchronous ASGI transport. Two dependency deprecation warnings remain. |
| GitHub Actions | IMPLEMENTED | `.github/workflows/ci.yml` runs locked backend checks and full Compose smoke. Hosted CI has not run. |
| Phase 2 identity and security | IN_PROGRESS | ADR 0002 and `backend/app/auth/tokens.py`. Signed-token tests cover valid identity and rejection of absent credentials, wrong audience, wrong issuer, expired tokens, ID tokens and wrong signatures. Browser login and logout are implemented and verified against the development realm. Tenant and project membership reads, a restricted runtime login, RLS, and access audit are implemented. Membership provisioning is operator-managed; mutation APIs and their audit events remain pending. |
| Phase 3 model registry | IN_PROGRESS | Tenant-scoped mock deployments and the authenticated list endpoint passed the two-identity PostgreSQL check. The opt-in Ollama route passed through LiteLLM on Colima. Tenant-level Ollama registration passed with two identities. The deterministic Reviewer 429 failover passed. Mock context and data-policy preflight passed through the isolated Compose stack. Reviewer 503, timeout, and authentication classification and durable attempt records also passed. Broader provider policies, cloud onboarding and egress remain pending. |
| Phase 4 sequential workflow | IN_PROGRESS | The synchronous LangGraph Planner → Executor → Reviewer slice runs against LiteLLM for mock and local Ollama and persists versioned outcomes. Idempotent submissions and recent completed runs are verified. Dynamic definitions and parallel/conditional workflows remain pending. |
| Phase 5 durable execution | IN_PROGRESS | The local workbench submits durable jobs, a separate worker claims them, and PostgreSQL stores role checkpoints. Cancellation, SSE, approvals and broader retry policy are pending. |
| Phases 6–10 | NOT_STARTED | See IMPLEMENTATION_PLAN.md. |

## Release acceptance

| Criterion | Result | Evidence or gap |
|---|---|---|
| AC-01 | PASS | Documented local Compose commands executed on ARM64. |
| AC-02 | PASS | Compose config validation exited zero. |
| AC-03 | PASS | Phase 1 Compose stack started, migration job exited successfully. |
| AC-04 | PASS | Alembic reported current head after startup. |
| AC-05 | PASS | Playwright exercised Keycloak Authorization Code with S256 PKCE, received a 200 from `/api/v1/me` with a real Keycloak access token, and returned to the signed-out page after logout. |
| AC-06 | NOT VERIFIED | Signed-token verification and authorization of the tenant, project and audit read APIs passed. Mutation authorization will require its own verification. |
| AC-07 | PASS | Two signed identities exercised the FastAPI read endpoints with migrated PostgreSQL. Cross-tenant project reads returned 404, and direct SQL under the restricted role could not see the other tenant. A reused connection retained no request scope. |
| AC-08 | NOT VERIFIED | Agent definitions are Phase 4. |
| AC-09 | NOT VERIFIED | Workflows are Phase 4. |
| AC-10 | PASS | The deterministic Reviewer 429 case passed through LiteLLM. The authorized backup succeeded once, and a tenant without it received 502. Broader failover cases remain pending. |
| AC-11 | PASS | Unit tests compared the full primary and backup Reviewer payloads. Only the model alias differed. PostgreSQL retained one Reviewer step with the original role ID and version. |
| AC-12 | PASS | The mock workflow checks full step input and reserved output before each call. Undersized routes return 422 or are skipped for an eligible Reviewer backup. Real-provider estimates are pending. |
| AC-13 | PASS | The local workbench received HTTP 202 while the worker was stopped. After worker startup the same Ollama job completed and its result reopened after signing in again. |
| AC-14 | NOT VERIFIED | Execution streaming is Phase 5. |
| AC-15 | PARTIAL | Queued cancellation passed both database race orders, tenant isolation and browser interaction. Running cancellation remains pending. |
| AC-16 | NOT VERIFIED | Approvals are Phase 5. |
| AC-17 | NOT VERIFIED | Tool permission enforcement is Phase 6. |
| AC-18 | NOT VERIFIED | Document ingestion is Phase 6. |
| AC-19 | NOT VERIFIED | Tenant vector retrieval is Phase 6. |
| AC-20 | NOT VERIFIED | Usage persistence is Phase 8. |
| AC-21 | NOT VERIFIED | Budget enforcement is Phase 8. |
| AC-22 | NOT VERIFIED | Read and access-denial events are persisted. Tenant-scoped reads were tested, and future mutation events still need coverage. |
| AC-23 | NOT VERIFIED | Diagnostics use real backend APIs, verified in browser. Broader console is Phase 7. |
| AC-24 | NOT VERIFIED | Release suite is incomplete. |
| AC-25 | NOT VERIFIED | Frontend production dependency audit found zero reported vulnerabilities. Full security scans are pending. |
| AC-26 | NOT VERIFIED | Phase 1 setup verified. Release documentation remains incomplete. |
| AC-27 | NOT VERIFIED | Development secrets generated into Git-ignored .env. Release secret scan is pending. |
| AC-28 | PASS | Deterministic upstream returned the expected response through LiteLLM without model credentials or GPU. |
| AC-29 | NOT VERIFIED | Local GPU deployment documentation is pending. |
| AC-30 | NOT VERIFIED | Current limitations recorded below. Release limitations depend on remaining phases. |

## Verification after the Phase 2 identity slice

The Compose smoke test again passed. It covered the migration head, frontend HTML, health probes, the deterministic LiteLLM response, HTTP 401 for a missing token through Nginx, and Keycloak discovery and signing-key metadata. Backend unit tests use locally signed tokens. A separate Playwright run verified real Keycloak browser sign-in and logout on an isolated Compose stack.

## Tenant and audit slice evidence

- `make config` passed. An isolated Compose project migrated first to `0002_tenant_access` and then to `0003_access_audit`. The final smoke test passed with migration head, liveness/readiness, LiteLLM mock, identity rejection, and Keycloak discovery.
- `scripts/check_tenant_isolation.py` passed against the migrated database. It checked two signed identities, explicit project grants, RLS and no bypass on the runtime role, pooled connection scope cleanup, and owner-only audit visibility. The identity signatures are from the test fixture; real browser login has separate verification above.
- The same isolation harness is wired into GitHub Actions. Hosted CI has not been run as part of this session.

## Current limitations

The stack is for local development on loopback. Keycloak uses its development database. The API uses a restricted PostgreSQL login. A trusted database operator currently provisions tenant and project membership. The standalone gateway is configured only for the deterministic mock. The local sign-in panel keeps tokens in memory. Reloading the application can require selecting Sign in again.

## Next implementation step

Define running cancellation at the role checkpoint and pre-dispatch boundaries. Verify that later roles are skipped and an in-flight model call retains an accurate outcome.

## Mock registry evidence

- `make config` and isolated Compose `make smoke` passed. Alembic reported `0004_model_registry` at head.
- The two-identity checker seeded two mock deployments using the same gateway alias and distinct IDs. Each identity saw its own metadata only. Cross-tenant and unknown IDs returned identical 404 responses. Direct SQL and pooled-connection checks passed under the restricted runtime role. An unsigned request through Nginx received 401.
- Ruff, mypy, and 13 backend tests passed. Host Ollama responds locally, but gateway connectivity and actual Ollama calls have not been verified.


## Ollama gateway evidence

- With the optional override, LiteLLM returned completion text from the host-local `qwen2.5-coder:14b` model over Colima. The deterministic mock still returned its expected response.
- Both default and optional Compose configurations validated. The isolated stack's smoke test passed at migration `0004_model_registry`. The relay allowed only POST chat and rejected model listing, downloads, and GET chat.
- The Ollama gateway alias remains operator-managed. Tenant-scoped registry metadata is available after migration 0005. No cloud provider was invoked.

## Tenant Ollama registry evidence

- Isolated Compose applied `0005_ollama_registry`. The two-identity check registered Ollama for one tenant, confirmed the other saw its own mock only, and checked cross-tenant denial through the API and direct SQL.
- Provider/alias constraints rejected a mismatched row. An attempted downgrade with Ollama rows failed, leaving the rows and migration head intact.
- Compose smoke, Ruff, mypy and all 13 backend tests passed.

## Sequential mock workflow evidence

- Isolated Compose applied `0006_mock_workflow`. The two-identity harness submitted a task to FastAPI, received three distinct ordered mock responses through actual LiteLLM, read the persisted result, and verified that the other tenant could not read or submit against the first tenant. An unauthenticated request through Nginx received 401.
- Compose configuration and smoke checks, Ruff, mypy and all 15 backend tests passed. Unit tests verify prior-step inputs and fail-fast behavior.
- The versioned synchronous workflow records completed outcomes. Partial execution, durable checkpoints, dynamic role definitions and failover are not implemented in this slice.

## Reviewer failover evidence

- Migrated the isolated stack to `0007_mock_failover_alias`. The mock upstream returned 429 for the Reviewer on the primary alias through LiteLLM. The app used the same payload for one tenant-eligible local backup attempt. The other tenant had no backup and received 502.
- PostgreSQL contained exactly one completed run across the two fixture tenants and one Reviewer step in that run. The stored step reports `aether-mock-backup` and `rate_limit`.
- Unit tests compared both gateway payloads and confirmed only the model alias changed. Ruff, mypy, 17 backend tests and Compose smoke passed.
- This slice covers one Reviewer rate-limit retry on two deterministic mock aliases. It does not cover duplicate HTTP submissions, general outage handling, real cloud routing or context limits.

## Mock route preflight evidence

- `0008_route_preflight` adds tenant classification floors and per-deployment limits. The gateway receives only calls that meet policy and fit estimated input plus reserved output.
- The isolated two-tenant Compose check passed a real mock 429 with an eligible backup, then rejected the undersized backup with 422 and denied an incompatible data classification with 403, even when the request asked for public classification. Compose smoke passed at migration head.
- Ruff, mypy and 22 backend tests passed. Tests verify that rejected candidates receive no calls and that a too-small Reviewer primary is skipped. The baseline harness passed again after fault injection was disabled.
- The estimator is deliberately conservative for mock routing. Real model tokenizers, egress and residency checks are pending.

## Gateway failure classification evidence

- Isolated Compose migrated to `0009_route_attempts`. LiteLLM mock upstream 503 and timeout (returned as HTTP 408 by LiteLLM) recovered through an eligible backup. HTTP 401 stopped with no backup even though one was configured. Unit tests also checked HTTP 504, HTTP 403 and a client-side read timeout.
- The authenticated attempts endpoint returned the original caller's success, failure, and policy-skip records, including for failed runs that had no completed result. The second tenant could not read those records. The test database retained one completed review for each successful recovery.
- Ruff, mypy and 28 backend tests passed. Duplicate submissions, worker interruption and broader outage policy remain pending.

## Local workspace and concurrent submissions

- PostgreSQL migrations `0010_workflow_idempotency` and `0011_local_workflow_alias` applied to the isolated Compose project. With a gateway barrier, two same-actor requests using the same key and input shared a run ID and triggered exactly three model calls total. The two-tenant check covered payload mismatch, cross-tenant rejection, completed replay, failed replay, and isolation of recent completed runs.
- Playwright signed in with Keycloak, selected Ollama, and received three role results from the host's `qwen2.5-coder:14b` through LiteLLM. The test reloaded the workspace and reopened the same persisted Ollama run from Recent runs. Frontend TypeScript checks passed. The [local setup guide](docs/local-workspace.md) documents account and workspace provisioning.
- Submission is synchronous. A process interruption can leave a reserved idempotency key pending. Worker delivery, checkpoint recovery, and in-flight status remain Phase 5 work. Hosted CI and cloud providers were outside this local verification.
- The follow-up full smoke run confirmed migration head and then failed with HTTP 504 on mock diagnostics. The isolated frontend also began timing out on health checks. Browser workflow and history checks had already passed. A clean smoke rerun and stable startup remain open.
- Local rerun passed against the running `aether-tenancy` Compose project. The workspace returned HTTP 200 on port 18082. `make smoke` passed at migration head and `scripts/check_ollama.py` returned text from both LiteLLM routes. No other running Compose projects were changed.

## Background execution and recovery

- The web workspace uses the authenticated Jobs API. PostgreSQL owns the queue and checkpoints. A dedicated worker login dispatches jobs under advisory locks. Model routing checks the original caller's tenant access. The local UI polls job status.
- Two signed identities verified concurrent same-key submission, changed-input rejection, status isolation, and three gateway attempts for one job. Synchronous API regression checks passed.
- Playwright submitted a real Ollama job while the worker was stopped and received 202. After worker startup, the same job completed. The browser opened its three outputs after signing in again.
- Recovery checks seeded two crash states. The saved Planner checkpoint resumed with only Executor and Reviewer calls. A persisted dispatch marker produced an Interrupted state with zero new calls. These checks simulated the persisted crash states.
- Compose config and smoke at `0012_workflow_jobs`, frontend type checking and production build, Ruff, mypy, and all 29 backend tests passed. Hosted CI was not run.

## Queued job cancellation

- Migration `0013_cancel_queued_jobs` adds the terminal state and limits the API database role to changing its caller-owned queued jobs to cancelled. The migration's downgrade guards against discarding existing cancellation records.
- The integration harness held the job row lock, then started both contenders in each order. Cancellation-first returned 200 with zero gateway calls. Worker-first returned 409 with three successful gateway calls. The other signed identity received 404 under both tenant paths. Repeating the cancel or original submission preserved cancelled state.
- Playwright used Keycloak to verify the queued cancel button, HTTP 200 and the terminal row status. Compose config and smoke, frontend type checking and production build, Ruff, mypy and 29 backend tests passed. Hosted CI was not run.
