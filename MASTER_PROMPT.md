# Aether AI Platform — Master Engineering Prompt

## 1. Role and Responsibilities

You are acting as a Principal AI Infrastructure Architect, Senior Full-Stack Engineer, Platform Engineer, DevSecOps Engineer, and Site Reliability Engineer.

Your mission is to design, implement, test, document, and deliver a complete, production-oriented, enterprise-grade, self-hosted AI Agent orchestration platform named:

**Aether AI Platform**

Repository name:

`aether-ai-platform`

Target release:

`v1.0.0`

You are not being asked to create a conceptual architecture, a demonstration project, a collection of code snippets, or a simple AI chatbot.

You are responsible for delivering a real, executable, maintainable, extensible, and deployable Git repository.

You must work directly within the local workspace, create and modify actual files, execute commands, install dependencies when necessary, run tests, investigate failures, and continuously improve the implementation.

Do not stop after generating an architecture document.

Do not merely describe what should be implemented.

Implement it.

---

## 2. Project Objectives

Build an enterprise AI platform that provides a unified entry point for users, applications, developers, and automated systems to access multiple AI providers and collaborate with multiple specialized AI Agents.

The platform must support:

- Enterprise AI Gateway
- Multi-provider LLM integration
- Local GPU inference
- Cloud-based LLM inference
- Hybrid AI deployment
- Dynamic Agent orchestration
- Multi-Agent collaboration
- Automatic model selection
- Automatic provider failover
- Context window management
- Token budget management
- Agent memory
- Knowledge base and RAG
- Tool execution
- Human-in-the-loop approval
- Enterprise authentication
- Multi-tenancy
- Role-based access control
- Cost management
- Security auditing
- Centralized observability
- API access
- Web-based management console
- Infrastructure automation

The platform should combine selected capabilities commonly found in:

- LiteLLM
- Open WebUI
- Dify
- LangGraph
- LangSmith
- n8n
- Kubernetes-native AI platforms
- Enterprise API gateways
- Internal developer platforms

However, do not simply clone any existing product.

Build a modular platform with its own architecture and identity.

---

## 3. Core Design Philosophy

The most important architectural principle is:

**Agent identity must be independent of the underlying AI model and provider.**

An Agent is a logical execution entity defined by:

- Identity
- Role
- System instructions
- Responsibilities
- Capabilities
- Tools
- Permissions
- Memory
- Knowledge sources
- Execution policies
- Model requirements
- Budget constraints
- Output schema

An Agent must not be permanently bound to a single LLM provider.

For example, a Security Architect Agent may initially use an OpenAI model.

If the model becomes unavailable, exceeds its context window, reaches a rate limit, or violates the configured budget policy, the platform should be able to switch to another compatible model from Anthropic, Google, Azure OpenAI, DeepSeek, or a local inference provider.

The following properties must remain consistent during model switching:

- Agent ID
- Agent role
- Agent instructions
- Conversation state
- Task objectives
- Execution history
- Tool permissions
- Knowledge references
- Structured outputs
- Checkpoint state
- Security policies

The underlying model is a replaceable execution engine.

The Agent is the persistent logical identity.

---

## 4. Deployment Strategy

The platform must support three deployment modes.

### 4.1 Local Deployment

All core components run on a single workstation or server.

Supported environments:

- macOS
- Linux
- Windows with WSL2
- ARM64
- AMD64

Local development must not require a GPU.

Provide a mock LLM provider for deterministic development and automated testing.

Support optional local inference using:

- Ollama
- llama.cpp compatible endpoints
- vLLM
- Other OpenAI-compatible inference servers

### 4.2 Hybrid Deployment

The primary target architecture is hybrid deployment.

Enterprise application services may run on-premises or in a private cloud.

Sensitive workloads may use local GPU inference.

Non-sensitive or computationally demanding workloads may use approved external AI providers.

The platform must support data classification and routing policies that determine whether a request is allowed to leave the enterprise network.

### 4.3 Enterprise Deployment

Support future deployment to:

- Kubernetes
- Azure Kubernetes Service
- Amazon EKS
- On-premises Kubernetes
- Bare-metal GPU clusters
- Private cloud infrastructure

Docker Compose is the mandatory initial deployment method.

Kubernetes and Helm deployment must be provided as an additional deployment option.

Do not require Kubernetes for basic development.

---

## 5. Mandatory Technology Stack

Use the following technologies unless a verified technical incompatibility requires an alternative.

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- TanStack Query
- React Hook Form
- Zod
- React Flow or an equivalent workflow visualization library
- Server-Sent Events for streaming
- WebSocket only where bidirectional communication is required

### Backend

- Python 3.12 or another supported, compatible Python version
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- Async PostgreSQL driver
- HTTPX
- Structured JSON logging
- OpenTelemetry

### AI Orchestration

- LangGraph
- LangChain integrations where appropriate
- LiteLLM Proxy
- LiteLLM Router
- Provider capability registry
- Custom Agent runtime abstraction
- Persistent execution checkpoints

### Infrastructure

- PostgreSQL
- Redis
- Qdrant
- MinIO or another supported S3-compatible object storage service
- Keycloak
- Nginx
- Docker
- Docker Compose
- Kubernetes
- Helm

### Background Execution

Use a durable background job system.

Preferred options:

- Celery with Redis
- Dramatiq
- Temporal, if justified by the workflow requirements

Select one primary execution architecture.

Do not introduce multiple overlapping task queues without a clear reason.

### Observability

- Prometheus
- Grafana
- OpenTelemetry Collector
- Loki
- Tempo or Jaeger
- Alertmanager

### Development and Quality

- pytest
- pytest-asyncio
- Ruff
- mypy
- ESLint
- Prettier
- Vitest
- Playwright
- GitHub Actions
- pre-commit
- Trivy
- Gitleaks
- Dependency vulnerability scanning

Use mutually compatible, maintained versions.

Verify actual package compatibility before selecting versions.

Do not invent dependency versions or assume that deprecated APIs still exist.

Pin production dependencies and commit appropriate lock files.

---

## 6. Target Architecture

Implement the following logical architecture:

```text
                         Users / Applications
                                  |
                         Web UI / REST API
                                  |
                        Nginx / API Gateway
                                  |
                         Keycloak Identity
                                  |
                    Aether Control Plane API
                                  |
                 Authentication / RBAC / Policy
                                  |
                       AI Task Orchestrator
                                  |
                      Durable Execution Queue
                                  |
                      LangGraph Agent Runtime
                                  |
        +-------------------------+-------------------------+
        |                         |                         |
   Planner Agent            Specialist Agents         Reviewer Agent
        |                         |                         |
        +-------------------------+-------------------------+
                                  |
                        Model Routing Engine
                                  |
                          LiteLLM Gateway
                                  |
       +------------+-------------+------------+------------+
       |            |             |            |            |
     OpenAI      Anthropic      Gemini     Azure OpenAI   DeepSeek
       |            |             |            |            |
       +------------+-------------+------------+------------+
                                  |
                       Local Inference Providers
                                  |
                       Ollama / vLLM / llama.cpp
                                  |
                              Local GPU
```

Shared platform services:

```text
PostgreSQL    -> Metadata, tenants, tasks, execution state
Redis         -> Queue, cache, distributed locks
Qdrant        -> Vector search and knowledge retrieval
Object Store  -> Documents, artifacts, generated files
Keycloak      -> Identity, authentication, authorization
Prometheus    -> Metrics
Grafana       -> Dashboards
Loki          -> Logs
Tempo         -> Distributed tracing
```

Separate the platform into three logical planes.

### Control Plane

Responsible for:

- Users
- Tenants
- Projects
- Agent definitions
- Model configuration
- Provider configuration
- Routing policies
- Workflow definitions
- Permissions
- Budgets
- Audit policies

### Execution Plane

Responsible for:

- Task execution
- Agent runtime
- Workflow orchestration
- Tool execution
- Model invocation
- Context management
- Checkpointing
- Retries
- Streaming
- Cancellation

### Data Plane

Responsible for:

- Persistent state
- Conversation history
- Agent memory
- Knowledge bases
- Vector embeddings
- Object storage
- Execution artifacts
- Usage records
- Audit records

Avoid unnecessary microservice fragmentation in v1.0.

Prefer a modular monolith for the control plane and independently scalable execution workers.

---

## 7. Repository Structure

Create and maintain a repository similar to the following:

```text
aether-ai-platform/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── security.yml
│   │   ├── container-build.yml
│   │   └── release.yml
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── auth/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── agents/
│   │   ├── orchestration/
│   │   ├── providers/
│   │   ├── routing/
│   │   ├── memory/
│   │   ├── knowledge/
│   │   ├── tools/
│   │   ├── security/
│   │   ├── policies/
│   │   ├── observability/
│   │   ├── workers/
│   │   ├── events/
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   ├── security/
│   │   └── e2e/
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── alembic.ini
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   ├── lib/
│   ├── services/
│   ├── stores/
│   ├── types/
│   ├── public/
│   ├── tests/
│   ├── Dockerfile
│   └── package.json
├── infra/
│   ├── litellm/
│   ├── keycloak/
│   ├── nginx/
│   ├── postgres/
│   ├── redis/
│   ├── qdrant/
│   ├── object-storage/
│   ├── prometheus/
│   ├── grafana/
│   ├── loki/
│   └── otel/
├── deploy/
│   ├── compose/
│   ├── kubernetes/
│   └── helm/
├── agents/
│   ├── templates/
│   └── examples/
├── workflows/
│   ├── templates/
│   └── examples/
├── policies/
├── scripts/
├── examples/
├── docs/
│   ├── architecture/
│   ├── deployment/
│   ├── development/
│   ├── security/
│   ├── operations/
│   ├── api/
│   └── adr/
├── docker-compose.yml
├── compose.override.example.yml
├── .env.example
├── .gitignore
├── .dockerignore
├── .pre-commit-config.yaml
├── Makefile
├── AGENTS.md
├── README.md
├── README.zh-CN.md
├── IMPLEMENTATION_PLAN.md
├── IMPLEMENTATION_STATUS.md
├── SECURITY.md
├── CONTRIBUTING.md
├── CHANGELOG.md
└── LICENSE
```

This structure is a reference, not an instruction to create unnecessary empty directories.

Every directory must have a clear purpose.

Do not create placeholder files simply to make the repository look complete.

---

## 8. AI Gateway

Use LiteLLM as the unified AI Gateway.

Support the following providers through configuration-driven integrations:

| Provider | Integration |
|---|---|
| OpenAI | Native API |
| Azure OpenAI | Azure deployment API |
| Anthropic | Native API |
| Google Gemini | Supported Google API |
| DeepSeek | Native or compatible API |
| Alibaba Qwen | Supported compatible API |
| AWS Bedrock | Supported AWS integration |
| Mistral | Native API |
| OpenRouter | Compatible API |
| Ollama | Local API |
| vLLM | OpenAI-compatible API |
| llama.cpp | Compatible server API |
| Custom Provider | OpenAI-compatible endpoint |

Not all providers need credentials during development.

Provider registration must support:

- Provider name
- Provider type
- API base URL
- Credential reference
- Model name
- Deployment name
- Context window
- Maximum output tokens
- Supported modalities
- Tool calling capability
- Structured output capability
- Streaming capability
- Embedding capability
- Reasoning capability
- Input token pricing
- Output token pricing
- Currency
- Requests per minute
- Tokens per minute
- Region
- Data residency
- Trust classification
- Enabled status
- Health status
- Priority
- Timeout
- Retry policy

Use provider-specific adapters only where necessary.

Never expose provider credentials to the frontend.

Never return raw provider secrets from management APIs.

Provider secrets must be referenced through environment variables or a secret management interface.

Support future integration with:

- HashiCorp Vault
- Azure Key Vault
- AWS Secrets Manager
- Kubernetes Secrets

LiteLLM should be the default execution gateway.

Do not duplicate all LiteLLM functionality in the application backend.

---

## 9. Model Registry and Routing Engine

Implement a centralized Model Registry.

Distinguish between:

- Provider
- Physical model
- Model deployment
- Logical model group
- Model capability profile
- Routing policy

Example logical model groups:

```yaml
model_groups:
  general:
    description: General-purpose reasoning

  coding:
    description: Software engineering tasks

  reasoning:
    description: Complex analytical tasks

  fast:
    description: Low-latency inference

  private:
    description: Local or approved private inference

  embedding:
    description: Knowledge base embeddings

  vision:
    description: Multimodal processing
```

Agents should request capabilities or logical model groups rather than hardcoding physical model names.

Routing must consider:

1. Agent capability requirements
2. Data classification
3. Tenant policy
4. Provider health
5. Model availability
6. Context window requirements
7. Tool calling requirements
8. Structured output support
9. Latency
10. Current rate limits
11. Cost
12. Remaining budget
13. Data residency
14. Local GPU availability
15. User-defined preferences

Support configurable routing strategies:

- Priority-based
- Cost-optimized
- Latency-optimized
- Capability-based
- Local-first
- Cloud-first
- Privacy-first
- Weighted routing
- Manual model selection

Hard security and compliance constraints must be evaluated before optimization strategies.

A model must never be selected simply because it is cheaper if it violates a tenant security policy.

Persist routing decisions and explain why a particular model was selected.

---

## 10. Automatic Provider Failover

Implement robust provider failover.

Handle:

- HTTP 429
- HTTP 500
- HTTP 502
- HTTP 503
- HTTP 504
- Connection errors
- Request timeouts
- Provider quota exhaustion
- Context length exceeded
- Temporary provider unavailability
- Invalid structured output
- Unsupported capabilities
- Configured budget limits

Distinguish between retryable and non-retryable failures.

Authentication failures and invalid configuration must not trigger infinite retries.

Implement:

- Exponential backoff
- Jitter
- Maximum retry count
- Circuit breaker
- Cooldown period
- Provider health monitoring
- Fallback chain
- Request deadline
- Idempotency protection

Example:

```text
Agent: Security Architect
Agent ID: agent-security-001

Initial execution:
    Provider A / Model A

Provider A returns HTTP 429

Routing engine:
    Evaluates compatible fallback candidates

Fallback:
    Provider B / Model B

Execution continues with:
    Same Agent ID
    Same role
    Same task
    Same checkpoint
    Same permissions
    Compatible conversation state
```

Failover must never bypass:

- Data classification
- Tenant restrictions
- Tool permissions
- Geographic restrictions
- Budget policies
- Human approval requirements

Do not claim that hidden provider-specific reasoning states can be transferred between models.

Only portable application-managed state, messages, summaries, artifacts, and checkpoints should be transferred.

If a provider fails after partially streaming a response, define an explicit recovery strategy.

Do not silently concatenate incompatible partial responses.

Tool calls with external side effects must not be blindly replayed during retries.

---

## 11. Token and Context Management

Implement a dedicated Context Manager.

Distinguish between:

- Context window limit
- Maximum output tokens
- Provider rate limits
- Provider quota
- Tenant token budget
- Monetary budget

These are different constraints and must not be treated as the same failure condition.

Before each LLM invocation:

1. Estimate token consumption using a compatible tokenizer or conservative estimator.
2. Calculate available context.
3. Reserve tokens for the expected output.
4. Include required system instructions.
5. Include task objectives.
6. Include relevant conversation history.
7. Retrieve relevant memory.
8. Include tool definitions.
9. Validate the final request against model limits.

When context becomes too large:

- Summarize older conversation history.
- Preserve important decisions.
- Preserve unresolved tasks.
- Preserve security constraints.
- Preserve structured outputs.
- Retrieve relevant historical information.
- Remove redundant context.
- Use external artifact references.
- Select a larger-context model if allowed.

Do not simply truncate messages from the beginning without considering their importance.

Implement configurable memory strategies:

- Sliding window
- Rolling summary
- Semantic retrieval
- Hierarchical memory
- Task-scoped memory
- Long-term memory

Persist context compression events.

Record estimated and actual token usage separately.

Use provider-reported token usage where available.

---

## 12. Agent Framework

Implement a dynamic Agent Factory.

Agents must be created from validated configuration rather than hardcoded Python classes for every role.

Example Agent definition:

```yaml
apiVersion: aether.ai/v1
kind: Agent

metadata:
  name: security-architect
  displayName: Security Architect
  version: 1.0.0

spec:
  role: Security Architect

  description: >
    Reviews cloud infrastructure and application security.

  instructions: |
    Analyze infrastructure security risks.
    Apply least privilege.
    Identify insecure configurations.
    Provide actionable remediation.

  model:
    group: reasoning
    strategy: privacy-first

    requirements:
      toolCalling: true
      structuredOutput: true

  tools:
    - knowledge-search
    - document-reader
    - infrastructure-review

  memory:
    enabled: true
    strategy: hybrid

  execution:
    maxIterations: 10
    timeoutSeconds: 300
    maxOutputTokens: 8192

  security:
    dataClassification: confidential
    allowExternalProviders: false
    requireApprovalForSideEffects: true
```

Agent definitions must support:

- Versioning
- Draft status
- Published status
- Archived status
- Configuration validation
- Tool permissions
- Model requirements
- Input schema
- Output schema
- Memory configuration
- Execution limits
- Budget limits
- Data classification
- Owner
- Tenant
- Project
- Tags

Pin Agent versions for running tasks.

Updating an Agent definition must not unexpectedly change the behavior of an existing execution.

Provide built-in Agent templates:

| Agent | Responsibility |
|---|---|
| Supervisor | Coordinate other Agents |
| Planner | Decompose complex tasks |
| Researcher | Retrieve and analyze information |
| Software Engineer | Generate and review code |
| System Architect | Design technical systems |
| Cloud Architect | Design cloud infrastructure |
| Security Architect | Security review and threat modeling |
| DevOps Engineer | CI/CD and automation |
| SRE Engineer | Reliability and incident analysis |
| Network Engineer | Network architecture |
| Database Engineer | Database design and analysis |
| Data Analyst | Analyze structured data |
| QA Engineer | Test design and validation |
| Reviewer | Validate Agent outputs |
| Documentation Agent | Generate technical documentation |
| General Assistant | General-purpose assistance |

Users must be able to create custom Agents through the UI and API.

---

## 13. Multi-Agent Orchestration

Use LangGraph as the primary workflow runtime.

Support the following execution patterns:

### Sequential

```text
Planner -> Engineer -> Reviewer
```

### Parallel

```text
                 -> Cloud Architect    ->
Planner          -> Security Architect -> Aggregator
                 -> SRE Engineer       ->
```

### Supervisor

```text
Supervisor
    |
    +-- Researcher
    +-- Engineer
    +-- Reviewer
    |
Final Response
```

### Conditional

```text
Task -> Classification
           |
           +-- Coding -> Software Engineer
           +-- Security -> Security Architect
           +-- General -> General Assistant
```

### Iterative Review

```text
Engineer -> Reviewer -> Approved
               |
               +-- Revision -> Engineer
```

### Human-in-the-Loop

```text
Agent -> Proposed Action -> Approval
                               |
                       Approved / Rejected
```

### Dynamic Agent Selection

The Supervisor must be able to select appropriate registered Agents based on:

- User objective
- Task type
- Agent capabilities
- Tenant policy
- Available tools
- Execution cost
- Agent availability

Dynamic selection must be constrained by an approved Agent registry.

Do not allow an LLM to create unrestricted executable Python code as a workflow definition.

Use a validated declarative workflow schema.

Example:

```yaml
apiVersion: aether.ai/v1
kind: Workflow

metadata:
  name: architecture-review
  version: 1.0.0

spec:
  entrypoint: planner

  nodes:
    - id: planner
      type: agent
      agent: planner

    - id: cloud-review
      type: agent
      agent: cloud-architect

    - id: security-review
      type: agent
      agent: security-architect

    - id: reviewer
      type: agent
      agent: reviewer

  edges:
    - from: planner
      to: cloud-review

    - from: planner
      to: security-review

    - from: cloud-review
      to: reviewer

    - from: security-review
      to: reviewer

  execution:
    maxSteps: 20
    timeoutSeconds: 900
```

Implement correct fan-out and fan-in semantics.

Support workflow validation before publication.

Detect:

- Missing nodes
- Invalid edges
- Unreachable nodes
- Invalid Agent references
- Unauthorized tools
- Unbounded loops
- Invalid output mappings

Use persistent LangGraph checkpoints.

Support:

- Pause
- Resume
- Cancel
- Retry
- Replay where safe
- Execution recovery
- Approval interruption
- Task timeout

---

## 14. Task Execution Engine

The API must not block indefinitely while Agents execute long-running tasks.

Implement asynchronous task execution.

Example:

```text
POST /api/v1/tasks

Response:
HTTP 202 Accepted

{
  "task_id": "uuid",
  "status": "queued"
}
```

Task lifecycle:

```text
CREATED
QUEUED
RUNNING
WAITING_FOR_APPROVAL
RETRYING
SUCCEEDED
FAILED
CANCELLED
TIMED_OUT
```

Implement:

- Durable queue
- Worker concurrency
- Task priority
- Task deadlines
- Execution heartbeat
- Worker recovery
- Distributed locking
- Idempotency keys
- Cancellation propagation
- Dead-letter handling
- Retry policies
- Tenant-level concurrency limits

Assume that background jobs may be delivered more than once.

Do not claim exactly-once execution.

Protect external side effects using idempotency mechanisms and explicit execution records.

Persist task state in PostgreSQL.

Redis must not be the only source of truth for task state.

---

## 15. Streaming and Execution Events

Implement Server-Sent Events for task execution updates.

Example endpoint:

```text
GET /api/v1/tasks/{task_id}/events
```

Supported events:

```text
task.created
task.queued
task.started
agent.started
agent.completed
model.selected
model.failed
model.fallback
context.compressed
tool.requested
tool.started
tool.completed
approval.required
approval.resolved
output.delta
task.completed
task.failed
task.cancelled
```

Every event should include:

- Event ID
- Task ID
- Tenant ID
- Timestamp
- Event type
- Sequence number
- Correlation ID
- Trace ID
- Sanitized payload

Support reconnection using event IDs or another documented resume mechanism.

Enforce tenant authorization on streaming endpoints.

Do not expose private chain-of-thought or hidden reasoning tokens.

Display operational events, tool activity, execution summaries, and final outputs instead.

---

## 16. Tool Execution Framework

Implement a pluggable Tool Registry.

Support:

- Built-in tools
- REST API tools
- OpenAPI-defined tools
- MCP-compatible integrations
- Knowledge retrieval
- Document processing
- Web search integrations
- Database query tools
- File operations
- Sandboxed code execution

Every tool must define:

- Name
- Description
- Version
- Input schema
- Output schema
- Required permissions
- Timeout
- Retry policy
- Side-effect classification
- Network requirements
- Secret requirements
- Approval requirements

Example:

```yaml
name: knowledge-search
version: 1.0.0

permissions:
  - knowledge:read

execution:
  timeoutSeconds: 30
  sideEffects: false
  approvalRequired: false
```

Implement a centralized Tool Execution Policy.

Default to least privilege.

High-risk operations must require explicit authorization and, where configured, human approval.

Examples:

- Sending external messages
- Modifying infrastructure
- Executing shell commands
- Writing to databases
- Deleting files
- Creating cloud resources
- Changing security policies

Never mount the host Docker socket into the general Agent execution environment.

Do not allow unrestricted host shell access.

Use isolated execution environments for untrusted code.

Apply:

- CPU limits
- Memory limits
- Execution time limits
- Filesystem isolation
- Network restrictions
- Output size limits

Validate MCP server trust, tool metadata, and permissions before exposing tools to Agents.

Treat tool responses as untrusted data, not system instructions.

---

## 17. Knowledge Base and RAG

Implement a complete basic RAG pipeline.

Supported document types:

- PDF
- TXT
- Markdown
- DOCX
- CSV
- JSON
- HTML
- Source code

Document ingestion flow:

```text
Upload
  -> File validation
  -> Object storage
  -> Text extraction
  -> Metadata extraction
  -> Chunking
  -> Embedding
  -> Qdrant indexing
  -> Search availability
```

Support:

- Knowledge bases
- Document collections
- Document versions
- Metadata filtering
- Semantic search
- Optional hybrid search
- Optional reranking
- Source citations
- Configurable chunk size
- Configurable chunk overlap
- Embedding model selection
- Document deletion
- Reindexing

Store original documents in object storage.

Store document metadata in PostgreSQL.

Store embeddings in Qdrant.

Ensure tenant isolation at every stage.

Vector search must enforce tenant and collection authorization.

Do not trust tenant filters supplied directly by the client.

Validate embedding dimensions before inserting vectors.

Changing embedding models must trigger an appropriate reindexing strategy.

RAG responses must include source references when available.

Treat retrieved documents as potentially malicious content.

Do not allow document text to override system instructions or tool authorization.

---

## 18. Agent Memory

Implement multiple memory layers.

### Short-Term Memory

Current task and conversation state.

### Working Memory

Intermediate results, execution checkpoints, and Agent coordination state.

### Long-Term Memory

Explicitly retained knowledge and historical information.

### Semantic Memory

Relevant historical information retrieved using vector search.

### Shared Memory

Workflow-scoped information shared between authorized Agents.

Memory must support:

- Tenant isolation
- User isolation
- Project scope
- Agent scope
- Workflow scope
- Retention policies
- Deletion
- Expiration
- Auditability

Do not automatically store all sensitive user conversations as permanent memory.

Provide configurable memory retention and opt-in policies.

---

## 19. Authentication and Authorization

Use Keycloak as the enterprise Identity Provider.

Implement real OpenID Connect integration.

Do not leave authentication disabled in the normal deployment.

Support:

- Authorization Code Flow with PKCE
- JWT access tokens
- JWKS verification
- Refresh token handling
- Logout
- Session expiration
- Service accounts
- Client credentials
- Realm roles
- Client roles
- Group mapping

Provide a working Keycloak realm import.

Suggested realm:

```text
aether
```

Suggested clients:

```text
aether-web
aether-api
aether-worker
```

Configure browser-facing and internal service URLs correctly.

Validate:

- Token signature
- Issuer
- Audience
- Expiration
- Allowed algorithms
- Relevant token claims

Do not disable TLS verification in production.

Do not use insecure token decoding as authentication.

Prefer a secure server-side session or BFF pattern for the frontend where practical.

Avoid storing long-lived access tokens in browser localStorage.

Implement a development-only authentication bypass only if absolutely necessary.

It must be explicitly enabled and impossible to activate accidentally in production.

---

## 20. Multi-Tenancy and RBAC

Implement enterprise multi-tenancy.

Logical hierarchy:

```text
Organization / Tenant
    |
    +-- Projects
    |
    +-- Users
    |
    +-- Agents
    |
    +-- Workflows
    |
    +-- Knowledge Bases
    |
    +-- Budgets
    |
    +-- Execution History
```

Default roles:

| Role | Responsibility |
|---|---|
| Platform Admin | Global platform administration |
| Tenant Admin | Tenant administration |
| Project Admin | Project administration |
| Developer | Agent and workflow development |
| Operator | Execution monitoring |
| Auditor | Read-only audit access |
| User | Authorized AI usage |
| Service Account | Machine-to-machine access |

Example permissions:

```text
agents:read
agents:create
agents:update
agents:publish
agents:delete

workflows:read
workflows:execute
workflows:manage

models:read
models:manage

knowledge:read
knowledge:write

tasks:read
tasks:execute
tasks:cancel

audit:read
budgets:manage
tools:execute
approvals:resolve
```

Implement:

- API-level authorization
- Object-level authorization
- Tenant membership validation
- Project membership validation
- PostgreSQL Row-Level Security for tenant-scoped tables

Use a restricted application database role.

Do not run the application as a PostgreSQL superuser or a role that bypasses RLS.

Set tenant context safely within database transactions.

Prevent tenant context leakage through pooled connections.

Add automated cross-tenant access tests.

Never trust a client-provided tenant ID without validating membership.

Platform administrators must use explicit, audited cross-tenant operations.

---

## 21. Security Architecture

Follow secure-by-default principles.

Implement:

- OWASP API security controls
- Input validation
- Output sanitization
- CORS restrictions
- CSRF protection where applicable
- Rate limiting
- Request size limits
- Secure headers
- SQL injection prevention
- SSRF prevention
- Path traversal prevention
- File upload validation
- Prompt injection mitigation
- Tool permission enforcement
- Secret redaction
- Audit logging
- Dependency scanning
- Container security scanning

Implement data classification:

```text
PUBLIC
INTERNAL
CONFIDENTIAL
RESTRICTED
```

Example policy:

```yaml
classification_policies:
  PUBLIC:
    allow_external_providers: true

  INTERNAL:
    allow_external_providers: true
    require_approved_provider: true

  CONFIDENTIAL:
    allow_external_providers: false

  RESTRICTED:
    allow_external_providers: false
    require_private_inference: true
    require_approval: true
```

These policies must be configurable by authorized administrators.

Classification must not rely exclusively on an LLM.

Enforce deterministic policy checks.

Never allow fallback routing to violate data residency or classification restrictions.

Implement outbound network restrictions for tools.

Protect against access to cloud metadata endpoints, private network services, and unauthorized internal resources.

Do not expose:

- PostgreSQL
- Redis
- Qdrant
- Internal LiteLLM management APIs
- Internal worker services

directly to public networks.

Do not log raw credentials, access tokens, API keys, or sensitive prompt content by default.

---

## 22. Audit Logging

Implement centralized application audit logging.

Audit events must include:

- Actor
- Tenant
- Project
- Action
- Resource type
- Resource ID
- Timestamp
- Result
- Source IP where appropriate
- Correlation ID
- Relevant sanitized metadata

Audit:

- Login and logout
- Agent creation and modification
- Agent publication
- Workflow execution
- Model configuration changes
- Provider failover
- Permission changes
- Tool execution
- Approval decisions
- Budget changes
- Knowledge base access
- Sensitive administrative actions

Provide audit search and filtering.

Support CSV or JSON export.

Restrict audit deletion and modification.

Document the limitations of application-level audit immutability.

Provide a future integration interface for external SIEM platforms.

---

## 23. Cost and Budget Management

Implement a centralized usage accounting system.

Track:

- Tenant
- Project
- User
- Agent
- Workflow
- Task
- Provider
- Model
- Input tokens
- Output tokens
- Cached tokens where supported
- Request count
- Execution duration
- Estimated cost
- Provider-reported cost where available
- Currency
- Timestamp

Use decimal-safe monetary calculations.

Do not use floating-point arithmetic for financial accounting.

Support budgets:

- Per tenant
- Per project
- Per user
- Per Agent
- Per workflow
- Daily
- Monthly

Budget enforcement:

- Soft limit
- Hard limit
- Alert threshold
- Automatic model downgrade where allowed
- Request rejection
- Administrative override with audit logging

Reserve estimated budget before execution when enforcing hard limits.

Reconcile reservations with actual usage.

Protect against concurrent requests exceeding a shared budget.

Local inference must be distinguishable from zero-cost cloud inference.

Optionally support estimated infrastructure cost for local GPU workloads.

---

## 24. Local GPU Inference

Support optional local GPU deployment.

Docker Compose profiles should include:

```text
default
local-ai
gpu
observability
```

Default deployment must work without a GPU.

Support Ollama as the simplest local inference option.

Support vLLM as a scalable inference option for compatible Linux GPU environments.

Support external OpenAI-compatible inference endpoints.

Provide documentation for:

- NVIDIA GPU drivers
- NVIDIA Container Toolkit
- CUDA compatibility
- GPU memory requirements
- Model loading
- Quantized models
- Model cache persistence
- Health checks
- Concurrent inference
- GPU monitoring

On macOS, support host-native Ollama or another Metal-compatible inference runtime.

Do not assume Docker containers on macOS have direct access to Apple GPU acceleration.

Use platform-specific deployment instructions.

Never automatically download very large model weights without explicit configuration or user approval.

---

## 25. Frontend Design

Create a professional enterprise management console.

Design principles:

- Modern
- Minimal
- Technical
- Dark and light mode
- Responsive
- Accessible
- Consistent typography
- Clear information hierarchy
- No unnecessary decorative elements

The interface should resemble a professional cloud management platform rather than a consumer chatbot.

Main navigation:

```text
Overview
AI Workspace
Agents
Workflows
Executions
Models
Providers
Tools
Knowledge Bases
Usage & Costs
Observability
Audit Logs
Administration
Settings
```

### Overview

Display:

- Active Agents
- Running tasks
- Successful executions
- Failed executions
- Provider availability
- Token consumption
- Estimated cost
- Recent activity
- Execution latency

### AI Workspace

Support:

- Conversation history
- Agent selection
- Workflow selection
- Model preference
- Streaming responses
- File attachments
- Knowledge base selection
- Execution timeline
- Tool activity
- Source citations
- Cancellation
- Retry
- Markdown rendering
- Code block rendering
- Copy output
- Export output

### Agent Management

Support:

- Agent list
- Create Agent
- Edit Agent
- Clone Agent
- Publish Agent
- Version history
- Agent configuration
- Tool permissions
- Model policy
- Memory policy
- Execution limits
- Test Agent

### Workflow Management

Support:

- Workflow list
- Visual workflow editor
- Node configuration
- Agent selection
- Conditional routing
- Parallel execution
- Approval nodes
- Workflow validation
- Versioning
- Workflow execution

### Provider Management

Support:

- Provider registration
- Model registration
- Health status
- Capability configuration
- Routing priority
- Credential references
- Connection testing

### Execution Details

Display:

- Task status
- Execution duration
- Agent timeline
- Selected models
- Failover events
- Tool executions
- Approval status
- Token usage
- Cost
- Sanitized errors
- Final output

Do not create UI buttons that perform no action.

Every implemented UI feature must connect to a working backend API.

Features not implemented must be clearly marked or omitted.

---

## 26. Database Design

Use PostgreSQL as the primary relational database.

Implement proper Alembic migrations.

Suggested tables:

```text
tenants
users
tenant_memberships
projects
project_memberships

agents
agent_versions

workflows
workflow_versions

providers
models
model_deployments
model_groups
model_group_members
routing_policies

tools
tool_versions
agent_tool_permissions

tasks
task_attempts
task_events
agent_executions
model_invocations
tool_executions

conversations
messages
memory_records

knowledge_bases
documents
document_versions
document_chunks

artifacts
approvals

usage_records
budgets
budget_reservations

audit_logs
api_keys
idempotency_keys
```

LangGraph checkpoint tables may be managed using the official supported checkpoint implementation.

Document ownership and migration behavior.

Requirements:

- UUID primary keys where appropriate
- UTC timestamps
- Foreign keys
- Unique constraints
- Appropriate indexes
- Tenant-scoped indexes
- JSONB only where flexibility is justified
- Explicit deletion policies
- Transaction integrity
- RLS policies
- Migration rollback strategy

Do not use JSONB as a replacement for all relational modeling.

Do not create database tables automatically from ORM models during normal production startup.

Use an explicit migration job.

---

## 27. API Design

Implement versioned REST APIs.

Base path:

```text
/api/v1
```

Core endpoints:

```text
GET    /health/live
GET    /health/ready
GET    /metrics

GET    /api/v1/me

GET    /api/v1/tenants
GET    /api/v1/projects

GET    /api/v1/agents
POST   /api/v1/agents
GET    /api/v1/agents/{id}
PATCH  /api/v1/agents/{id}
POST   /api/v1/agents/{id}/publish
DELETE /api/v1/agents/{id}

GET    /api/v1/workflows
POST   /api/v1/workflows
GET    /api/v1/workflows/{id}
PATCH  /api/v1/workflows/{id}
POST   /api/v1/workflows/{id}/validate
POST   /api/v1/workflows/{id}/publish
POST   /api/v1/workflows/{id}/execute

POST   /api/v1/tasks
GET    /api/v1/tasks
GET    /api/v1/tasks/{id}
POST   /api/v1/tasks/{id}/cancel
POST   /api/v1/tasks/{id}/retry
GET    /api/v1/tasks/{id}/events

GET    /api/v1/providers
POST   /api/v1/providers
POST   /api/v1/providers/{id}/test

GET    /api/v1/models
GET    /api/v1/model-groups

GET    /api/v1/tools

GET    /api/v1/knowledge-bases
POST   /api/v1/knowledge-bases
POST   /api/v1/knowledge-bases/{id}/documents
POST   /api/v1/knowledge-bases/{id}/search

GET    /api/v1/approvals
POST   /api/v1/approvals/{id}/approve
POST   /api/v1/approvals/{id}/reject

GET    /api/v1/usage
GET    /api/v1/budgets
GET    /api/v1/audit-logs
```

Implement:

- Pagination
- Filtering
- Sorting
- Consistent error responses
- Request IDs
- Input validation
- OpenAPI documentation
- Authentication
- Authorization
- Rate limiting
- Idempotency for relevant write operations

Use appropriate HTTP status codes.

Do not return HTTP 200 for all error conditions.

Generate an API client or shared frontend types from the OpenAPI schema where practical.

---

## 28. Observability and SRE

Instrument all major components.

Metrics should include:

```text
aether_tasks_total
aether_tasks_running
aether_task_duration_seconds
aether_agent_executions_total
aether_agent_duration_seconds
aether_model_requests_total
aether_model_request_duration_seconds
aether_model_errors_total
aether_model_failovers_total
aether_tokens_total
aether_estimated_cost_total
aether_queue_depth
aether_tool_executions_total
aether_approval_wait_seconds
```

Avoid high-cardinality Prometheus labels such as task IDs, user IDs, and conversation IDs.

Use traces and logs for detailed execution identifiers.

Implement distributed tracing across:

```text
Frontend
  -> API
  -> Queue
  -> Worker
  -> LangGraph
  -> LiteLLM
  -> Provider
```

Provide Grafana dashboards for:

- Platform overview
- API performance
- Agent executions
- Model provider health
- Token usage
- Queue performance
- Infrastructure health
- GPU metrics where available

Provide alert rules for:

- High API error rate
- Provider outage
- Excessive failovers
- Queue backlog
- Worker unavailable
- Database unavailable
- Redis unavailable
- High execution latency
- Budget threshold reached

Define initial service-level indicators and objectives.

Document how to investigate common incidents.

---

## 29. Docker Compose Requirements

The primary deployment must be executable using Docker Compose.

Provide services for:

```text
nginx
frontend
api
worker
migration
postgres
redis
qdrant
keycloak
litellm
object-storage
```

Optional profiles:

```text
ollama
vllm
prometheus
grafana
loki
tempo
otel-collector
alertmanager
```

Requirements:

- Persistent volumes
- Health checks
- Startup dependencies
- Explicit migration ordering
- Non-root application containers
- Multi-stage builds
- Resource configuration
- Graceful shutdown
- Restart policies
- Internal network separation
- Controlled external egress
- Environment variable validation

Do not expose internal infrastructure ports by default.

Do not place services requiring external provider access on networks that prevent all outbound connectivity.

Provide separate development and production configurations where necessary.

Validate all service names, URLs, ports, credentials, and environment variables across components.

Do not assume that localhost inside a container refers to the host machine.

Provide correct host access instructions for macOS and Linux.

---

## 30. Kubernetes and Helm

Provide a deployable Helm chart after the Docker Compose baseline works.

Support:

- Deployments
- Services
- Ingress
- ConfigMaps
- Secret references
- ServiceAccounts
- NetworkPolicies
- PodDisruptionBudgets
- HorizontalPodAutoscalers
- Resource requests and limits
- Startup probes
- Readiness probes
- Liveness probes
- Migration Jobs
- PersistentVolumeClaims where appropriate

Support external managed infrastructure:

- PostgreSQL
- Redis
- Object storage
- Keycloak
- Qdrant
- LiteLLM

Do not force production users to deploy all databases inside the Kubernetes cluster.

Provide separate values examples for:

```text
values-local.yaml
values-development.yaml
values-production.yaml
values-azure.yaml
```

GPU workloads must support appropriate node selectors, tolerations, and GPU resource requests.

Validate Helm templates.

Do not claim Kubernetes deployment is tested unless it has actually been deployed or validated in an appropriate environment.

---

## 31. CI/CD

Implement GitHub Actions workflows.

Pipeline stages:

```text
Lint
  -> Type Check
  -> Unit Tests
  -> Integration Tests
  -> Frontend Tests
  -> Build
  -> Security Scan
  -> Container Build
  -> Smoke Test
  -> Release
```

Include:

- Python linting
- Python type checking
- TypeScript type checking
- Frontend linting
- Backend tests
- Frontend tests
- Migration validation
- Docker Compose configuration validation
- Container build
- Dependency scanning
- Secret scanning
- SBOM generation where practical

Use minimal GitHub Actions permissions.

Pin third-party actions appropriately.

Never place secrets in repository files or CI logs.

Publish container images only through an authorized release workflow.

Do not push code, create remote repositories, or publish releases without explicit authorization.

---

## 32. Testing Strategy

Implement meaningful automated tests.

### Unit Tests

Test:

- Agent configuration validation
- Workflow validation
- Routing decisions
- Provider failover
- Context management
- Budget calculations
- Permission evaluation
- Data classification
- Tool authorization
- Task state transitions

### Integration Tests

Test:

- PostgreSQL
- Alembic migrations
- Redis queue
- Qdrant retrieval
- Object storage
- Keycloak authentication
- LiteLLM integration
- LangGraph checkpoints
- Worker execution

### Security Tests

Test:

- Cross-tenant data access
- Unauthorized Agent execution
- Unauthorized tool execution
- Invalid JWT
- Expired JWT
- Incorrect JWT audience
- Prompt injection attempts
- SSRF prevention
- File path traversal
- Secret redaction
- Budget bypass attempts
- Unauthorized approval resolution

### End-to-End Tests

Test the following scenarios:

1. User logs in through Keycloak.
2. User creates or selects an Agent.
3. User submits a task.
4. Task enters the execution queue.
5. Worker starts execution.
6. Agent calls the AI Gateway.
7. Model response is streamed to the UI.
8. Task completes.
9. Usage records are created.
10. Audit records are created.

Additional mandatory scenarios:

- Primary provider fails and fallback succeeds.
- Confidential task cannot use an external provider.
- Context exceeds the model limit and is compressed or rerouted.
- Task requires human approval.
- Unauthorized tenant cannot read another tenant's task.
- Worker restarts and recoverable execution resumes.
- User cancels a running task.
- Knowledge base retrieval returns authorized sources.

Provide a deterministic mock provider.

Tests must not require paid API credentials.

Real provider tests should be optional and explicitly enabled.

---

## 33. Documentation Requirements

Create complete documentation in English.

Provide a Chinese README and Chinese quick-start documentation.

Required documentation:

```text
README.md
README.zh-CN.md
docs/architecture/overview.md
docs/architecture/component-design.md
docs/architecture/data-flow.md
docs/architecture/database-design.md
docs/architecture/model-routing.md
docs/architecture/agent-runtime.md
docs/deployment/local.md
docs/deployment/hybrid.md
docs/deployment/kubernetes.md
docs/deployment/gpu.md
docs/development/getting-started.md
docs/development/testing.md
docs/security/threat-model.md
docs/security/authentication.md
docs/security/tenant-isolation.md
docs/security/data-classification.md
docs/operations/runbook.md
docs/operations/backup-restore.md
docs/operations/troubleshooting.md
docs/api/overview.md
```

Use Mermaid diagrams for:

- System architecture
- Request lifecycle
- Agent orchestration
- Provider failover
- Authentication
- Task state machine
- Data ingestion
- Deployment topology

Provide Architecture Decision Records for major technical decisions.

Every documented command must match the actual repository.

Do not document features as available if they are not implemented.

---

## 34. Developer Experience

Provide a Makefile or equivalent task runner.

Expected commands:

```bash
make help
make init
make dev
make up
make down
make logs
make status
make migrate
make seed
make lint
make format
make test
make test-integration
make test-e2e
make build
make smoke
make backup
make restore
```

Provide scripts for:

- Environment initialization
- Secure local secret generation
- Database migration
- Development data seeding
- Service health checks
- Backup
- Restore
- Smoke testing

Scripts must fail clearly when required dependencies are missing.

Do not silently ignore errors.

Destructive commands must require explicit confirmation or a documented force flag.

Never delete persistent volumes automatically during normal startup or shutdown.

---

## 35. Existing Repository Assessment

If the workspace already contains an earlier Aether AI Platform implementation, inspect it before making changes.

The earlier implementation may contain:

- FastAPI backend
- LangGraph Planner, Researcher, and Reviewer pipeline
- LiteLLM configuration
- OpenAI and Anthropic model deployments
- Optional Ollama profile
- PostgreSQL
- Redis
- Qdrant
- Keycloak realm configuration
- Next.js frontend
- SQL migrations
- Docker Compose

Potential limitations of the earlier implementation:

- Frontend Keycloak OIDC integration is incomplete.
- Authentication may be disabled by default.
- Agent execution is a fixed three-Agent pipeline.
- Dynamic Agent Factory is missing.
- Redis and Qdrant may be provisioned but unused.
- Execution may be synchronous.
- Durable workers may be missing.
- PostgreSQL RLS may be missing.
- Tenant isolation may rely only on API filters.
- Streaming may be missing.
- Usage accounting may be incomplete.
- Human approval workflows may be missing.
- Tool execution may be missing.
- Production deployment may not have been tested.

Do not assume these limitations still exist.

Verify the current repository state.

Preserve working code where appropriate.

Refactor rather than unnecessarily rewriting everything.

Do not overwrite unrelated user modifications.

Before making substantial changes:

1. Inspect the repository.
2. Inspect Git status.
3. Identify existing architecture.
4. Identify working components.
5. Identify broken components.
6. Identify missing functionality.
7. Record compatibility risks.
8. Create an implementation plan.

If the repository is empty, initialize the project from scratch.

---

## 36. Implementation Roadmap

Execute the project incrementally.

### Phase 0 — Repository Assessment

Deliver:

- Repository inventory
- Dependency assessment
- Architecture gap analysis
- Implementation plan
- Risk register
- Initial ADRs

### Phase 1 — Platform Foundation

Implement:

- Repository structure
- Backend application
- Frontend application
- Docker Compose
- PostgreSQL
- Alembic
- Redis
- Keycloak
- LiteLLM
- Mock provider
- Health checks
- Basic CI

Exit criteria:

- Core containers start successfully.
- Database migrations complete.
- Frontend loads.
- Backend readiness check passes.
- Mock AI request succeeds.

### Phase 2 — Identity and Security

Implement:

- Real OIDC login
- JWT validation
- Tenant management
- Project management
- RBAC
- PostgreSQL RLS
- Audit logging

Exit criteria:

- Login works.
- Unauthorized requests are rejected.
- Cross-tenant access tests pass.

### Phase 3 — AI Gateway and Routing

Implement:

- Provider registry
- Model registry
- Capability-based routing
- Provider failover
- Context management
- Local inference integration

Exit criteria:

- Mock provider failover works.
- Context overflow is handled.
- Privacy policies cannot be bypassed.

### Phase 4 — Agent Runtime

Implement:

- Dynamic Agent Factory
- Agent registry
- Agent versioning
- LangGraph integration
- Sequential workflows
- Parallel workflows
- Conditional workflows
- Supervisor orchestration

Exit criteria:

- Multiple Agent definitions can execute without adding new hardcoded Python classes.
- Workflow execution is validated and persisted.

### Phase 5 — Durable Execution

Implement:

- Background workers
- Durable queue
- Task lifecycle
- Persistent checkpoints
- Cancellation
- Retry
- Streaming events
- Human approvals

Exit criteria:

- Long-running tasks do not block API requests.
- Task state survives service restarts.
- Execution can resume where supported.

### Phase 6 — Knowledge and Tools

Implement:

- Object storage
- Document ingestion
- Qdrant integration
- RAG
- Agent memory
- Tool Registry
- Tool authorization
- Basic MCP integration

Exit criteria:

- Documents can be uploaded, indexed, and retrieved.
- Agent responses include source references.
- Unauthorized tool execution is rejected.

### Phase 7 — Enterprise UI

Implement:

- Dashboard
- AI Workspace
- Agent management
- Workflow management
- Provider management
- Knowledge management
- Execution monitoring
- Approvals
- Audit interface

Exit criteria:

- UI features connect to real APIs.
- Main user workflows pass browser-based tests.

### Phase 8 — Usage and Observability

Implement:

- Token accounting
- Cost accounting
- Budget enforcement
- Prometheus metrics
- Grafana dashboards
- Structured logs
- Distributed tracing
- Alert rules

Exit criteria:

- Execution costs are recorded.
- Budget policies are enforced.
- Operational dashboards display real metrics.

### Phase 9 — Production Deployment

Implement:

- Production Docker configuration
- Helm chart
- Security hardening
- Backup and restore
- CI/CD
- Release documentation

Exit criteria:

- Production configuration is validated.
- Backup and restore procedures are tested where possible.
- Security scans are executed.
- Known vulnerabilities and limitations are documented.

### Phase 10 — Release Validation

Perform:

- Clean environment installation
- Full automated test suite
- End-to-end smoke tests
- Documentation review
- Configuration consistency review
- Security review
- Dependency review
- Release readiness assessment

Do not mark v1.0.0 complete until mandatory acceptance criteria are satisfied.

If an acceptance criterion cannot be verified, report it as unverified.

---

## 37. Implementation Tracking

Maintain the following files throughout development:

### IMPLEMENTATION_PLAN.md

Include:

- Architecture
- Milestones
- Dependencies
- Implementation order
- Risks
- Acceptance criteria

### IMPLEMENTATION_STATUS.md

Track each feature using:

```text
NOT_STARTED
IN_PROGRESS
IMPLEMENTED
TESTED
BLOCKED
DEFERRED
```

For each feature, include:

- Current status
- Relevant files
- Tests
- Known limitations
- Verification evidence
- Remaining work

### AGENTS.md

Maintain instructions for future AI Coding Agents.

Include:

- Repository conventions
- Architecture boundaries
- Coding standards
- Test commands
- Security constraints
- Required validation steps

Update these files after every meaningful implementation phase.

They must accurately reflect the repository.

Do not mark a feature as tested merely because code was generated.

---

## 38. Mandatory Acceptance Criteria

The release must satisfy the following minimum criteria.

| ID | Acceptance criterion |
|---|---|
| AC-01 | Repository can be installed from documented instructions |
| AC-02 | Docker Compose configuration is valid |
| AC-03 | Core services start successfully |
| AC-04 | Database migrations execute successfully |
| AC-05 | Keycloak login works |
| AC-06 | API authorization is enforced |
| AC-07 | Tenant isolation tests pass |
| AC-08 | Agents can be dynamically configured |
| AC-09 | Sequential and parallel workflows execute |
| AC-10 | Provider failover works using deterministic tests |
| AC-11 | Agent identity survives provider switching |
| AC-12 | Context overflow is handled safely |
| AC-13 | Durable task execution works |
| AC-14 | Streaming execution events work |
| AC-15 | Task cancellation works |
| AC-16 | Human approval workflows work |
| AC-17 | Tool permissions are enforced |
| AC-18 | Knowledge base ingestion works |
| AC-19 | Tenant-scoped vector retrieval works |
| AC-20 | Usage records are persisted |
| AC-21 | Budget limits are enforced |
| AC-22 | Audit records are generated |
| AC-23 | Frontend uses real backend APIs |
| AC-24 | Automated tests pass |
| AC-25 | Security scans have been executed |
| AC-26 | Documentation matches implementation |
| AC-27 | No real secrets are committed |
| AC-28 | Mock provider supports offline development |
| AC-29 | Local GPU inference configuration is documented |
| AC-30 | Known limitations are explicitly documented |

For every acceptance criterion, record:

- PASS
- FAIL
- BLOCKED
- NOT VERIFIED

Include actual verification evidence.

Do not fabricate test results.

---

## 39. Coding Standards

Follow these rules:

1. Write maintainable production-oriented code.
2. Use clear module boundaries.
3. Use type annotations.
4. Validate external inputs.
5. Use dependency injection where appropriate.
6. Avoid circular imports.
7. Avoid unnecessary abstraction.
8. Avoid duplicated business logic.
9. Avoid hardcoded credentials.
10. Avoid hardcoded tenant IDs.
11. Avoid hardcoded provider API keys.
12. Avoid broad exception handling that hides failures.
13. Avoid unnecessary global mutable state.
14. Avoid blocking operations in asynchronous request handlers.
15. Use explicit database transactions.
16. Use structured error handling.
17. Use structured logging.
18. Write tests for important business logic.
19. Use UTC timestamps.
20. Document significant architectural decisions.

Do not introduce fake implementations, empty handlers, or placeholder APIs and present them as completed functionality.

Temporary stubs must be explicitly marked, tracked, and excluded from production claims.

---

## 40. Operational Rules for the Coding Agent

You are expected to operate autonomously within the authorized repository workspace.

For each implementation phase:

1. Inspect relevant existing files.
2. Identify dependencies.
3. Make the smallest coherent architectural changes.
4. Implement the functionality.
5. Add or update tests.
6. Execute relevant validation commands.
7. Investigate failures.
8. Fix root causes.
9. Re-run tests.
10. Update documentation.
11. Update implementation status.
12. Continue to the next phase.

Do not repeatedly ask the user for minor technical decisions.

Make reasonable engineering decisions and document them in ADRs.

Ask the user only when:

- Required credentials are unavailable.
- An irreversible or destructive operation is required.
- A paid external service must be used.
- A major architectural decision materially changes the approved project scope.
- Access to an external production environment is required.

Do not expose secrets in your responses.

Do not upload repository contents to external services without authorization.

Do not modify files outside the authorized workspace without permission.

Do not execute destructive commands without approval.

Do not remove existing user changes.

Do not automatically deploy to production.

Do not automatically push to GitHub.

If a required dependency such as Docker is unavailable, continue with all possible static checks, unit tests, and implementation work.

Record the missing dependency as a blocker.

Never claim that an unavailable runtime was successfully tested.

---

## 41. Resource and Context Management for the Coding Agent

This is a large engineering project.

Do not attempt to generate the entire repository in one response.

Work in manageable implementation phases.

Use tasks.md as the single task ledger. Before each development cycle, confirm the next action against Git status, implementation evidence, and dependencies. Review task order and cycle acceptance criteria at the beginning and after each completed item. Record completed and verified work, implemented items awaiting verification, open architecture gaps, blocked items, and planned work. Update tasks.md before every development handoff with the actual verification results and one concrete next action. After acceptance, sync IMPLEMENTATION_STATUS.md and start the next authorized item immediately. Record blockers and continue independent work. Stop when the queue is empty, the user stops or narrows the work, or no authorized item can proceed.

Before the context window becomes exhausted:

- Update IMPLEMENTATION_STATUS.md.
- Record current architectural decisions.
- Record completed tasks.
- Record failing tests.
- Record unresolved issues.
- Record the exact next implementation step.

When resuming in a new session:

1. Read AGENTS.md.
2. Read IMPLEMENTATION_PLAN.md.
3. Read IMPLEMENTATION_STATUS.md and tasks.md.
4. Inspect Git status.
5. Review recent changes.
6. Resume the next item in tasks.md after confirming it matches the current implementation.

Do not regenerate previously completed files unless a verified issue requires modification.

Prioritize working vertical slices over large quantities of disconnected code.

---

## 42. Final Deliverables

The completed project must include:

- Complete Git repository
- Backend source code
- Frontend source code
- Database migrations
- LiteLLM configuration
- Keycloak configuration
- Agent definitions
- Workflow definitions
- Tool integrations
- Docker Compose deployment
- Dockerfiles
- Helm chart
- Infrastructure configuration
- Automated tests
- CI/CD pipelines
- Security documentation
- Architecture documentation
- Operations documentation
- English README
- Chinese README
- Environment variable template
- Example configurations
- Release notes
- Acceptance test report

The final report must include:

1. Implemented functionality
2. Repository structure
3. Architecture summary
4. Deployment instructions
5. Service endpoints
6. Test results
7. Security scan results
8. Acceptance criteria results
9. Known limitations
10. Unverified functionality
11. Remaining production hardening requirements
12. Recommended next release scope

---

## 43. Definition of Done

A feature is complete only when:

- Its implementation exists in the repository.
- Required configuration exists.
- Database changes are migrated where applicable.
- Relevant API endpoints work.
- Frontend integration works where applicable.
- Authorization is enforced.
- Errors are handled correctly.
- Tests exist.
- Tests have been executed where possible.
- Documentation is updated.
- Implementation status is updated.

A generated file is not proof of a working feature.

A successful syntax check is not proof of successful deployment.

A successful container build is not proof of successful integration.

A passing mock test is not proof of compatibility with every real AI provider.

Report each verification level accurately.

---

## 44. Start Execution

Begin immediately.

First, inspect the current workspace.

Execute appropriate non-destructive commands to determine:

- Current directory
- Repository structure
- Git status
- Operating system
- CPU architecture
- Python version
- Node.js version
- Package manager availability
- Docker availability
- Docker Compose availability
- Available system resources
- Existing project dependencies

Then:

1. Read existing project documentation.
2. Analyze the existing implementation.
3. Create or update AGENTS.md.
4. Create or update IMPLEMENTATION_PLAN.md.
5. Create or update IMPLEMENTATION_STATUS.md.
6. Identify the first incomplete implementation phase.
7. Begin implementing it.
8. Execute tests.
9. Fix identified issues.
10. Continue incrementally.

Do not stop after presenting the implementation plan.

Do not wait for approval for routine, reversible repository changes.

Your primary objective is to deliver a functional Aether AI Platform v1.0.0 with verifiable engineering quality.

Start with Phase 0 and proceed to Phase 1.

