# Implementation status

| Feature | Status | Files and evidence |
|---|---|---|
| Phase 0 assessment | IMPLEMENTED | Repository inventory, risks and stack decisions in IMPLEMENTATION_PLAN.md and ADR 0001. |
| Phase 1 services | TESTED | `make config` and `make up` passed on Docker/Colima ARM64. PostgreSQL, Redis, Keycloak, LiteLLM, mock upstream, Next.js, FastAPI and Nginx started. |
| Migration and readiness | TESTED | `make smoke PYTHON=python3` found Alembic head `0001_platform_installation`, checked readiness and fetched the Keycloak discovery document. The first startup failed because SQLAlchemy asyncio lacked greenlet. Added the asyncio extra, regenerated the lock files and reran startup. |
| Diagnostics through browser and gateway | TESTED | HTTP smoke returned the deterministic mock completion. Playwright clicked **Run mock request** and displayed **Aether mock is ready.** |
| Local quality checks | TESTED | Frontend type check and production build passed. Ruff, mypy, and all 13 backend tests passed in Python 3.12. A mock transport fixture was corrected to use the asynchronous ASGI transport. Two dependency deprecation warnings remain. |
| GitHub Actions | IMPLEMENTED | `.github/workflows/ci.yml` runs locked backend checks and full Compose smoke. Hosted CI has not run. |
| Phase 2 identity and security | IN_PROGRESS | ADR 0002 and `backend/app/auth/tokens.py`. Signed-token tests cover valid identity and rejection of absent credentials, wrong audience, wrong issuer, expired tokens, ID tokens and wrong signatures. Browser login and logout are implemented and verified against the development realm. Tenant membership, RLS and audit are pending. |
| Phases 3–10 | NOT_STARTED | See IMPLEMENTATION_PLAN.md. |

## Release acceptance

| Criterion | Result | Evidence or gap |
|---|---|---|
| AC-01 | PASS | Documented local Compose commands executed on ARM64. |
| AC-02 | PASS | Compose config validation exited zero. |
| AC-03 | PASS | Phase 1 Compose stack started, migration job exited successfully. |
| AC-04 | PASS | Alembic reported current head after startup. |
| AC-05 | PASS | Playwright exercised Keycloak Authorization Code with S256 PKCE, received a 200 from `/api/v1/me` with a real Keycloak access token, and returned to the signed-out page after logout. |
| AC-06 | NOT VERIFIED | Signed-token verification tested for `GET /api/v1/me`. Tenant and project authorization are incomplete. |
| AC-07 | NOT VERIFIED | Cross-tenant isolation is Phase 2. |
| AC-08 | NOT VERIFIED | Agent definitions are Phase 4. |
| AC-09 | NOT VERIFIED | Workflows are Phase 4. |
| AC-10 | NOT VERIFIED | Failover is Phase 3. |
| AC-11 | NOT VERIFIED | Agent identity through failover depends on Phases 3 and 4. |
| AC-12 | NOT VERIFIED | Context preflight is Phase 3. |
| AC-13 | NOT VERIFIED | Durable task execution is Phase 5. |
| AC-14 | NOT VERIFIED | Execution streaming is Phase 5. |
| AC-15 | NOT VERIFIED | Cancellation is Phase 5. |
| AC-16 | NOT VERIFIED | Approvals are Phase 5. |
| AC-17 | NOT VERIFIED | Tool permission enforcement is Phase 6. |
| AC-18 | NOT VERIFIED | Document ingestion is Phase 6. |
| AC-19 | NOT VERIFIED | Tenant vector retrieval is Phase 6. |
| AC-20 | NOT VERIFIED | Usage persistence is Phase 8. |
| AC-21 | NOT VERIFIED | Budget enforcement is Phase 8. |
| AC-22 | NOT VERIFIED | Application audit is Phase 2. |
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

## Current limitations

The stack is for local development on loopback. Keycloak uses its development database. API and migration currently share the development database owner; Phase 2 must split the runtime and migration database roles before serving tenant data. The standalone gateway is configured only for the deterministic mock. The local sign-in panel keeps tokens in memory. Reloading the application can require selecting Sign in again.

## Next implementation step

Add PostgreSQL tenant and project membership with a separate restricted runtime role and RLS. Resolve memberships from the verified Keycloak subject, add authorized tenant and project API reads, and verify isolation with two identities.
