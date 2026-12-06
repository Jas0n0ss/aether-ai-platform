# Aether engineering instructions

Read MASTER_PROMPT.md, IMPLEMENTATION_PLAN.md, and IMPLEMENTATION_STATUS.md before resuming. Inspect Git status and preserve existing edits. MASTER_PROMPT.md is the engineering specification. ARCHITECTURE.md records the earlier workstation concept.

- Keep FastAPI as the control plane, LiteLLM as the model gateway, and LangGraph as the Agent runtime. Put durable execution in workers. PostgreSQL owns durable state.
- Keep Agent identity, role definitions, and checkpoints independent of provider credentials and deployment IDs.
- Use typed, validated interfaces and explicit Alembic migrations. Keep API responses free of credentials, raw upstream errors, and private reasoning.
- Tenant authorization and classification must precede routing. Future tenant-scoped tables require RLS and a restricted database role. Do not expose internal services, give agents a host shell, or let tools bypass approval.
- Use `make test`, `make config`, and `make smoke` for relevant validation. Record actual command results and incomplete acceptance criteria in IMPLEMENTATION_STATUS.md after each phase.
- Keep production and development claims distinct. Do not deploy, publish, or remove volumes without authorization.

The Phase 2 API verifies RSA-signed access tokens from the configured issuer and JWKS endpoint. Keep browser sign-in and tenant authorization tracked separately from token verification.

## Task lifecycle and handoff

- Use [tasks.md](tasks.md) as the canonical task ledger. Read it at the start of each development session, inspect Git status and current evidence, and resume the marked task from its recorded checkpoint.
- Review dependency order, queue layout, and the current development cycle before starting and after each acceptance check. Keep stable IDs. Put blockers and trust boundaries first, then the smallest verifiable product outcome. Define each cycle by its deliverable and acceptance criteria. Record the reason for reordering, splitting, or changing the cycle.
- In tasks.md record completed and verified work with actual commands and outcomes, implemented work awaiting verification, open architecture gaps, blocked or unfinished items, and planned items. Before any handoff keep one next item with an action, dependencies, and an acceptance check. Update the ledger even when a session is partial or blocked. Sync release evidence in IMPLEMENTATION_STATUS.md and milestone changes in IMPLEMENTATION_PLAN.md.
- After an item passes, update the ledger and proceed to the next eligible item in the same authorized development session. Record blockers and proceed with independent work. Stop when the queue is empty, the user stops or narrows the work, or no authorized item can proceed. Link tasks.md and name the next item in the handoff.
