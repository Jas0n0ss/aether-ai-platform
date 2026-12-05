# Aether engineering instructions

Read MASTER_PROMPT.md, IMPLEMENTATION_PLAN.md, and IMPLEMENTATION_STATUS.md before resuming. Inspect Git status and preserve existing edits. MASTER_PROMPT.md is the engineering specification. ARCHITECTURE.md records the earlier workstation concept.

- Keep FastAPI as the control plane, LiteLLM as the model gateway, and LangGraph as the Agent runtime. Put durable execution in workers. PostgreSQL owns durable state.
- Keep Agent identity, role definitions, and checkpoints independent of provider credentials and deployment IDs.
- Use typed, validated interfaces and explicit Alembic migrations. Keep API responses free of credentials, raw upstream errors, and private reasoning.
- Tenant authorization and classification must precede routing. Future tenant-scoped tables require RLS and a restricted database role. Do not expose internal services, give agents a host shell, or let tools bypass approval.
- Use `make test`, `make config`, and `make smoke` for relevant validation. Record actual command results and incomplete acceptance criteria in IMPLEMENTATION_STATUS.md after each phase.
- Keep production and development claims distinct. Do not deploy, publish, or remove volumes without authorization.

The Phase 2 API verifies RSA-signed access tokens from the configured issuer and JWKS endpoint. Keep browser sign-in and tenant authorization tracked separately from token verification.
