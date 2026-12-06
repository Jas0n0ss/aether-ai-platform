# Implementation plan

## Phase 0 assessment

The repository has an unborn Git branch and three existing untracked documents: MASTER_PROMPT.md, ARCHITECTURE.md, and TODO.md. There is no application, deployment, dependency manifest, migration, or CI to preserve. The prior workstation design uses Vite, SQLite and an embedded gateway. The master specification requires Next.js, PostgreSQL and LiteLLM Proxy. Retain the earlier document as product history and implement the master stack.

The assessment host is Darwin ARM64 with 11 logical CPUs, 18 GiB RAM, and 21 GiB free. Node 26 and npm are available on the host. Python 3.12 and Node 24 will run in containers. Docker Engine 29.5.2 is reachable through Colima. The standalone docker-compose 5.6.1 works; this host does not discover it as a Docker CLI plugin.

## Milestones and gates

| Phase | Work and dependencies | Gate |
|---|---|---|
| 0 | Inventory, risk register, plan and initial ADR | Assessment documented |
| 1 | FastAPI, Next.js, PostgreSQL, Redis, Alembic, Nginx, LiteLLM, Keycloak, deterministic mock, Compose and CI | Containers healthy, migration current, UI loads, mock completes through gateway |
| 2 | Keycloak OIDC/PKCE, JWT validation, tenant/project membership, restricted DB role, RLS, audit | Login, authorization and cross-tenant tests |
| 3 | Registry, eligible model routing, context preflight, failover, Ollama | Deterministic recovery, overflow and privacy tests |
| 4 | Agent versions, validated LangGraph workflows, supervisor | Dynamic definitions, persisted sequential/parallel/conditional execution |
| 5 | PostgreSQL-backed background worker, task state, SSE, checkpoints, cancellation, approvals | Recovery and replay boundaries verified |
| 6 | Object storage, Qdrant, RAG and policy-controlled tools | Authorized ingestion, retrieval and tool tests |
| 7 | Management console | Main views pass browser tests over real APIs |
| 8 | Usage, budgets and observability stack | Verified accounting and live telemetry |
| 9 | Helm, release automation, backups and hardening | Deployment, backup and security validation |
| 10 | Clean setup and acceptance review | All release criteria have actual evidence |

## Risk register

| Risk | Mitigation |
|---|---|
| ARM64 and Linux AMD64 images may differ | Verify actual manifests and retain a Linux CI run |
| Compose plugin discovery varies | Makefile accepts an explicit Compose command |
| Phase 1 has no application login | Bind development entry points to loopback and expose only a bounded, fixed mock request |
| Provider or registry availability | Keep automated smoke tests deterministic and free of external model credentials |
| Authentication and RLS added after schema bootstrapping | Ship no client-accessible tenant operations before implementing Phase 2 |
| Large observability and inference images | Stage infrastructure by ownership and phase, keep basic development GPU free |

## Phase 3 networking dependency

The Phase 1 mock and LiteLLM share an internal Docker network. Before enabling cloud models, give the gateway a controlled outbound path while keeping the mock upstream and model management API private. Configure and test the egress policy for local-only workloads before enabling provider failover.
