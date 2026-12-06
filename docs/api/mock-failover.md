# Verify Reviewer failover with local mock providers

The Planner and Executor use the primary mock. The Reviewer can retry once on a 429, 503, or timeout using the tenant's enabled `aether-mock-backup` registry entry. The only change between calls is the gateway alias. Before any workflow model call, Aether checks the full serialized role input and previous steps, plus a 32-token output reserve, against declared context and output limits. The estimate uses UTF-8 bytes plus framing headroom for the mock workflow. A smaller context can skip a Reviewer primary before a call. This produces `context_limit` rather than `rate_limit` in the run.

The tenant sets a minimum data classification and an operator declares each deployment's maximum classification. A request may raise the classification. It cannot lower the tenant minimum. Restricted workloads have no eligible route in this mock workflow. An ineligible context returns 422, and a policy block returns 403. These checks apply to the mock aliases only. They do not attest real provider tokenizers, residency or external network controls. A completed run stores one Reviewer step with the final alias and `fallback_reason: "rate_limit"`. Without an eligible local backup the request fails and no completed run is saved.

Run this on a disposable Compose project using free local ports. The checker creates two test tenants and registers a backup for only one of them. It then lowers the backup limits and classification ceiling to verify rejection. The rate-limit injection defaults to off.

```sh
make init
export COMPOSE_PROJECT_NAME=aether-failover
export AETHER_PORT=18084 AETHER_IDENTITY_PORT=18085
export AETHER_MOCK_REVIEW_RATE_LIMIT=1 AETHER_TEST_FAILOVER=1
make up
export AETHER_TEST_OWNER_URL="postgresql+asyncpg://aether:$(sed -n 's/^POSTGRES_PASSWORD=//p' .env)@postgres:5432/aether"
docker-compose --env-file .env exec -T -e AETHER_TEST_OWNER_URL -e AETHER_TEST_FAILOVER api python - < scripts/check_tenant_isolation.py
unset AETHER_TEST_OWNER_URL AETHER_MOCK_REVIEW_RATE_LIMIT AETHER_TEST_FAILOVER
```

Use `docker compose` instead of `docker-compose` if using the Compose plugin. The two aliases are test deployments backed by the same deterministic mock service. This check covers the application's one-step failover and persistence, not independent provider availability or concurrent submissions.


To check additional faults, set `AETHER_MOCK_REVIEW_FAILURE` to `503`, `timeout`, or `401`, recreate the mock provider and pass `AETHER_TEST_FAILOVER_REASON` into the checker as `upstream_unavailable`, `timeout`, or `authentication` respectively. Keep `AETHER_TEST_FAILOVER=1` for these checks so the fixture includes an eligible backup. A 401/403 from the gateway is terminal regardless of backup eligibility.

Route attempts record the Agent ID and version, selected alias, attempt sequence, outcome and a sanitized reason. They do not store prompts, provider response bodies or credentials. Fetch them using `GET /api/v1/tenants/{tenant_id}/mock-runs/{run_id}/attempts` as the original caller. If execution fails before it can save a completed run, the API supplies the trace ID in `X-Aether-Run-Id`. A gateway call interrupted before recording its outcome is outside the guarantee of this synchronous slice.
