<h1 align="center">
  <img src="docs/architecture/assets/aether-readme-banner.svg" width="1000" alt="Aether AI Platform">
</h1>

<p align="center"><strong>Self-hosted model gateway and Agent orchestration</strong></p>

<p align="center">
  <a href="#start-locally">Quick start</a> ·
  <a href="#architecture-at-a-glance">Data flow</a> ·
  <a href="docs/architecture/overview.md">Architecture guide</a> ·
  <a href="IMPLEMENTATION_STATUS.md">Implementation status</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

> **Local workspace preview.** Sign in, submit a task, and view the three Agent outputs from mock or real Ollama inference. Jobs run in the background and remain visible after reload. Cloud providers are pending.

Aether aims to give people and applications one entry point for running specialized Agents with cloud or local models. Each Agent has a role, instructions, and permissions. Aether’s design keeps those properties and the task state in the application so a compatible model can resume the same step after a provider failure.

**Try it today:** send a fixed request through FastAPI and LiteLLM Proxy to a local mock provider. The diagnostic needs no GPU or paid API key.

## Architecture at a glance

<p align="center">
  <img src="docs/architecture/assets/aether-target-architecture.svg" width="570" alt="Aether target architecture from the enterprise console to cloud and private AI">
</p>

*Target architecture. See the [architecture guide](docs/architecture/overview.md#what-runs-today) for the services running today.*

1. **Entry and identity.** Nginx routes the Next.js web interface and API traffic. Keycloak provides the identity service. The browser signs in through Keycloak, and FastAPI verifies access tokens. Tenant permissions are in progress.
2. **Application and execution.** FastAPI accepts tasks and checks tenant access. A background worker claims tasks from PostgreSQL. LangGraph runs the Agent steps and the worker stores each completed role output.
3. **Model access.** LiteLLM gives the API a common interface to model providers. Aether's planned routing policy chooses eligible deployments by capability, data policy, context, and budget. The current gateway has one configured local mock model.
4. **Shared services.** PostgreSQL and Redis already run in Compose. Qdrant, S3-compatible storage, and the observability services shown above are planned.

For example, if an approved cloud model rate-limits a Reviewer, the planned router can retry with a compatible Ollama model. The Reviewer keeps its Agent ID, instructions, permissions, task input, and application checkpoint. Aether would block the switch if no alternative satisfies the task policy or model requirements.

## Status and technology stack

| Area | Technology | Current status |
|---|---|---|
| Web and API | Next.js, React, TypeScript, Tailwind CSS, TanStack Query, Python 3.12, FastAPI | Local diagnostics page and API are working. |
| Model gateway | LiteLLM Proxy, OpenAI-compatible mock | The mock request works end to end. Cloud and local model configuration and failover are planned. |
| Database and infrastructure | PostgreSQL, SQLAlchemy, Alembic, Redis, Docker Compose, Nginx | Services start locally. Alembic applies migrations and the API checks readiness. |
| Identity | Keycloak, PyJWT | Development realm is running. Browser login uses Authorization Code with S256 PKCE. Tenant permissions and database isolation are pending. |
| Agent runtime | LangGraph, PostgreSQL worker | The local workflow supports queued execution and role-level recovery. Streaming is planned. |
| Knowledge and operations | Qdrant, S3-compatible storage, Prometheus, Grafana, Loki, OpenTelemetry | Knowledge retrieval, telemetry and production deployment are planned. |

See the [implementation plan](IMPLEMENTATION_PLAN.md) for phase order and the [release acceptance record](IMPLEMENTATION_STATUS.md#release-acceptance) for verification and remaining work.

See the [task ledger](tasks.md) for completed work, verification, remaining gaps, and development cycles.

## Start locally

**To run real local tasks from the browser**, follow the [personal workspace setup](docs/local-workspace.md). It includes account setup, workspace initialization and Ollama. The commands below start the mock-only stack.

Requires Docker Engine, Docker Compose (plugin or standalone), Make, OpenSSL, and Python 3 for the smoke script. Initial image and dependency downloads need network access.

```sh
make init
make config
make up
make smoke PYTHON=python3
```

Open [the diagnostics page](http://127.0.0.1:8080/) and select **Run mock request**. The expected result is **Aether mock is ready.** The local [Keycloak development console](http://127.0.0.1:8081/auth/) uses bootstrap user `aether-admin`. `make init` generates the password in the ignored `.env` file. Keep this development configuration bound to loopback.

Use `make status` and `make logs` to inspect services. `make down` stops them and preserves volumes. If you change the default ports in `.env`, set `AETHER_BASE_URL` and `AETHER_IDENTITY_URL` to the matching URLs when running smoke.

Existing development installs should rerun `make init` before `make up` to add the separate database runtime credential. See the [tenant setup and isolation check](docs/tenancy.md).

[Optional Ollama setup](docs/ollama.md) connects the internal gateway to an installed host model.

## Repository guide

| Path | Contents |
|---|---|
| [backend/](backend/) | FastAPI app, mock provider, Alembic migrations, and backend tests |
| [frontend/](frontend/) | Next.js diagnostics UI and pinned npm dependencies |
| [infra/](infra/) | Nginx, Keycloak, and LiteLLM configuration |
| [scripts/](scripts/) | Environment setup and smoke checks |
| [docs/](docs/) | Architecture walkthroughs, API reference, and design decisions |

## Development checks

Use Python 3.12 with both locked backend dependency files in the same virtual environment. Use Node 24 for frontend commands.

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-dev.txt
(cd frontend && npm ci)
make test lint PYTHON=.venv/bin/python
```

Read the [API overview](docs/api/overview.md) for currently exposed endpoints, the [architecture decisions](docs/adr/0001-platform-foundation.md) for implementation tradeoffs, and the [master engineering specification](MASTER_PROMPT.md) for the release target.

To sign in, create an enabled user in the Keycloak **aether** realm and set a password, then select **Sign in** on the diagnostics page. The bootstrap administrator manages Keycloak from the **master** realm. `make up` configures the public web client for the local app address. After a port change or when upgrading an existing development realm, run `make identity-config` with the same Compose configuration.
