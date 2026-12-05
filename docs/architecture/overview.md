# How Aether works

[简体中文](overview.zh-CN.md) · [Back to README](../../README.md)

Aether is a self-hosted platform designed to coordinate specialized AI Agents and call models from multiple suppliers. An **Agent** is a role with instructions, permissions, and a task, such as reviewing a draft. A **model** generates the response for that role. Aether's design gives the Agent a stable identity so an eligible replacement model can continue the same step when the primary model fails.

**What you can try today:** the local diagnostics page sends a real request through Aether's API and model gateway to a deterministic mock provider. This verifies the request path without a GPU or paid API credentials. Agent workflows, real provider routing, and automatic failover are planned. See the [implementation status](../../IMPLEMENTATION_STATUS.md) for evidence and remaining work.

## What runs today

```mermaid
flowchart LR
    Browser["Your browser"] --> Nginx["Nginx · local entry"]
    Nginx -->|Page| UI["Next.js · diagnostics"]
    Nginx -->|API request| API["FastAPI · backend"]
    API --> Gateway["LiteLLM Proxy · model gateway"]
    Gateway --> Mock["Mock provider · fixed reply"]
    API -->|Readiness| DB[("PostgreSQL")]
    API -->|Readiness| Redis[("Redis")]
    API -->|Signing keys for token verification| Keycloak["Keycloak · development identity"]
    Migration["Alembic · startup migration"] --> DB
```

1. Open [the local diagnostics page](http://127.0.0.1:8080/) after following the [quick start](../../README.md#start-locally). Nginx serves the Next.js page and routes the API calls from the same address.
2. Click **Run mock request**. FastAPI constructs a fixed test request and sends it to LiteLLM. LiteLLM forwards it to the local mock provider, which returns **Aether mock is ready.**
3. The page also calls the readiness endpoint. The backend checks for a database record created by Alembic, pings Redis, and checks whether LiteLLM is ready. The separate model diagnostic verifies that a completion can actually pass through LiteLLM.

Keycloak currently hosts a development identity domain called the `aether` realm. The API's `GET /api/v1/me` endpoint verifies an access token against configured signing keys, issuer, audience, and expiration. The development browser flow uses Authorization Code with S256 PKCE. The API accepts a valid realm-issued access token and rejects requests without a token. Tenant permissions are still in progress.

## Technology stack

| Layer | Technology | What it does in Aether |
|---|---|---|
| Deployment | Docker Compose and Nginx | Starts the services on one machine. Nginx gives the browser one address for the page and selected API routes. |
| Web interface | Node.js 24, Next.js, React, TypeScript, Tailwind CSS, TanStack Query | Renders the diagnostics page and handles loading, errors, and results from the API. |
| Application API | Python 3.12, FastAPI, Pydantic, HTTPX | Defines HTTP endpoints, validates data, and calls internal services asynchronously. |
| Relational database | PostgreSQL 17, SQLAlchemy, asyncpg, Alembic | Stores the platform installation record today. Alembic applies versioned schema changes before the API starts. PostgreSQL is the planned durable store for tasks and tenant data. |
| Redis | Redis 7.4 | Checked by the readiness endpoint today. Planned to serve as the broker for background jobs. |
| Identity | Keycloak and PyJWT | Keycloak provides realm discovery and public signing keys. PyJWT verifies tokens at the API boundary. |
| Model access | LiteLLM Proxy and an OpenAI-compatible mock | LiteLLM gives the backend one model API. The repository currently configures one deterministic local model named `aether-mock`. |

Exact package versions are recorded in the [frontend lockfile](../../frontend/package-lock.json) and [backend dependency lock](../../backend/requirements.txt). Service images and network wiring are in [Docker Compose](../../docker-compose.yml). Backend tests use pytest, Ruff, and mypy. The repository includes a [GitHub Actions workflow](../../.github/workflows/ci.yml) for these checks and the Compose smoke test.

## How a future Agent task will run

```mermaid
flowchart LR
    User["User or API client"] --> Control["FastAPI · identity, permissions, task submission"]
    Control --> Queue["Redis · job delivery"]
    Queue --> Worker["Celery worker · execute task"]
    Worker --> Graph["LangGraph · Agent steps and checkpoints"]
    Graph --> Router["Aether routing policy"]
    Router --> Gateway["LiteLLM · model calls"]
    Gateway --> Cloud["Approved cloud models"]
    Gateway --> Local["Approved local models · Ollama"]
    Control --> State[("PostgreSQL · durable task state")]
    Graph --> State
```

- **Control plane.** FastAPI will check identity and tenant permissions, accept tasks, and manage Agent definitions and model policies.
- **Execution plane.** A worker will pick up a task through Redis. LangGraph will run the required Agent steps and record checkpoints so supported tasks can resume. Status updates are planned to reach the browser through Server-Sent Events, a one-way HTTP stream.
- **Data plane.** PostgreSQL will hold durable task state. The planned knowledge service will store original files in S3-compatible object storage and use Qdrant to find relevant passages by meaning. Later operations phases add metrics, logs, tracing, and Helm deployment.

**Planned failover example:** a Reviewer uses an approved cloud model and gets a rate limit error. Aether checks whether an alternative supports the same inputs, tools, and output format and is allowed by the task's data policy and remaining budget. If a compatible Ollama model is configured, Aether can retry with the same Reviewer ID, versioned instructions, task inputs, and checkpoint. The attempt and its outcome can be recorded separately from the final step result. Provider-specific hidden reasoning is outside the portable state.

## Local boundaries and where to read next

- The default browser entry and Keycloak development console bind to localhost on ports `8080` and `8081`. PostgreSQL, Redis, and LiteLLM have no published host ports in the default Compose file.
- The browser sends requests to Aether. The server holds the gateway credential, and the current mock path stays inside the Docker model network.
- Use the [API overview](../api/overview.md) for endpoints, the [implementation plan](../../IMPLEMENTATION_PLAN.md) for milestones, and the [architecture decisions](../adr/0001-platform-foundation.md) for the tradeoffs. The [master engineering specification](../../MASTER_PROMPT.md) defines the release target.
