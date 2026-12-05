# Aether AI Platform

[简体中文](README.zh-CN.md) · [Architecture and technology stack](docs/architecture/overview.md)

Aether is a self-hosted platform for model routing and Agent workflows. The current foundation provides a Next.js diagnostics page, a FastAPI service, PostgreSQL migrations, Redis, and a deterministic model request through LiteLLM Proxy. Keycloak runs a development realm. Feature and release status are tracked in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

## Start locally

Requires Docker Engine, Docker Compose (plugin or standalone), Make, OpenSSL, and Python 3 for the smoke script. Initial image and dependency downloads need network access. The diagnostic makes no requests to paid providers and needs neither a GPU nor a provider API key.

```sh
make init
make config
make up
make smoke PYTHON=python3
```

Open [the diagnostics page](http://127.0.0.1:8080/) and select **Run mock request**. Keycloak's development console is at [port 8081](http://127.0.0.1:8081/auth/). Its bootstrap user is `aether-admin`; `make init` generates the password in the ignored `.env` file. The API has an authenticated identity endpoint at `GET /api/v1/me`. Its verification is tested with locally signed tokens. Browser sign-in, Keycloak client provisioning and tenant access are still in Phase 2. Keep this development configuration bound to loopback.

Use `make status` and `make logs` for service details. `make down` stops services and preserves volumes. Override the development ports in `.env` if needed, and set `AETHER_BASE_URL` and `AETHER_IDENTITY_URL` to the matching URLs when running smoke.

## Development checks

Use Python 3.12 with both locked backend dependency files in the same virtual environment. Use Node 24 for frontend commands.

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-dev.txt
(cd frontend && npm ci)
make test lint PYTHON=.venv/bin/python
```

The architectural source of truth is [MASTER_PROMPT.md](MASTER_PROMPT.md). See [the implementation plan](IMPLEMENTATION_PLAN.md) and [the foundation ADR](docs/adr/0001-platform-foundation.md) for dependency order and decisions.

See the [API overview](docs/api/overview.md) for the current endpoints and their response behavior.
