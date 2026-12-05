# ADR 0001: Start with a modular control plane

Status: accepted

The master specification supersedes earlier implementation suggestions. Use a Next.js UI behind Nginx, FastAPI and PostgreSQL for the control plane, and a separate LiteLLM process for provider transport. Phase 1 runs one local loopback deployment with a deterministic OpenAI-compatible mock upstream. Keycloak is provisioned for Phase 2; the only application operation in Phase 1 is a fixed diagnostic against the mock model.

Use explicit Alembic migrations. Persist runtime state in PostgreSQL as it is introduced. Redis is provisioned for future Celery jobs and is not the source of truth. Keep Qdrant and object storage for the ingestion phase where their integration can be exercised.
