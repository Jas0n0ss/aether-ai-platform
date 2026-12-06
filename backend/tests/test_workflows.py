import asyncio
import json

import httpx
import pytest

from app.gateway import GatewayUnavailable
from app.routing import Classification, LocalRoute, RouteBlocked, effective_classification
from app.workflows import AgentStep, run_workflow

PRIMARY = LocalRoute("aether-mock", 16384, 32, "confidential")
BACKUP = LocalRoute("aether-mock-backup", 16384, 32, "confidential")


def test_workflow_passes_prior_steps_in_order() -> None:
    roles = ["planner", "executor", "reviewer"]
    seen: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "aether-mock"
        role = roles[len(seen)]
        assert body["messages"][0]["content"].startswith(f"aether:{role}:1\n")
        payload = json.loads(body["messages"][1]["content"])
        assert payload["task"] == "test task"
        assert [step["role_id"] for step in payload["prior"]] == seen
        assert [step["output"] for step in payload["prior"]] == [f"output {r}" for r in seen]
        seen.append(role)
        return httpx.Response(200, json={"choices": [{"message": {"content": f"output {role}"}}]})

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            result = await run_workflow(gateway, "test task", primary=PRIMARY)
        assert [step.role_id for step in result.steps] == seen == roles
        assert all(step.role_version == "1" for step in result.steps)

    asyncio.run(run())


def test_workflow_stops_after_failed_step() -> None:
    calls = 0

    def respond(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(502)

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            with pytest.raises(GatewayUnavailable):
                await run_workflow(gateway, "test task", primary=PRIMARY)

    asyncio.run(run())
    assert calls == 1


@pytest.mark.parametrize("backup_enabled", [True, False])
def test_reviewer_failover_preserves_request(backup_enabled: bool) -> None:
    requests: list[dict[str, object]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 3:
            return httpx.Response(429)
        return httpx.Response(200, json={"choices": [{"message": {"content": "mock result"}}]})

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            if not backup_enabled:
                with pytest.raises(GatewayUnavailable):
                    await run_workflow(gateway, "same task", primary=PRIMARY)
                assert len(requests) == 3
                return
            result = await run_workflow(gateway, "same task", primary=PRIMARY, reviewer_backup=BACKUP)
        assert len(requests) == 4
        assert requests[3] == (requests[2] | {"model": "aether-mock-backup"})
        assert [step.role_id for step in result.steps] == ["planner", "executor", "reviewer"]
        assert result.steps[-1].role_version == "1"
        assert result.steps[-1].model_alias == "aether-mock-backup"
        assert result.steps[-1].fallback_reason == "rate_limit"

    asyncio.run(run())


@pytest.mark.parametrize(
    ("backup", "classification", "reason"),
    [
        (LocalRoute("aether-mock-backup", 200, 32, "confidential"), "internal", "context_limit"),
        (LocalRoute("aether-mock-backup", 16384, 8, "confidential"), "internal", "context_limit"),
        (LocalRoute("aether-mock-backup", 16384, 32, "internal"), "confidential", "data_policy"),
    ],
)
def test_reviewer_429_cannot_use_ineligible_backup(
    backup: LocalRoute, classification: Classification, reason: str
) -> None:
    calls: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content)["model"])
        if len(calls) == 3:
            return httpx.Response(429)
        return httpx.Response(200, json={"choices": [{"message": {"content": "mock"}}]})

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            with pytest.raises(RouteBlocked) as blocked:
                await run_workflow(
                    gateway, "test task", primary=PRIMARY,
                    reviewer_backup=backup, classification=classification,
                )
        assert blocked.value.reason == reason

    asyncio.run(run())
    assert calls == ["aether-mock"] * 3


def test_reviewer_skips_primary_that_cannot_fit_prior_steps() -> None:
    calls: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content)["model"])
        return httpx.Response(200, json={"choices": [{"message": {"content": "x" * 250}}]})

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            result = await run_workflow(
                gateway, "test task", primary=LocalRoute("aether-mock", 750, 32, "confidential"),
                reviewer_backup=BACKUP,
            )
        assert result.steps[-1].fallback_reason == "context_limit"

    asyncio.run(run())
    assert calls == ["aether-mock", "aether-mock", "aether-mock-backup"]


def test_restricted_floor_blocks_before_gateway_call() -> None:
    def respond(_: httpx.Request) -> httpx.Response:
        pytest.fail("restricted input reached the gateway")

    async def run() -> None:
        classification = effective_classification("public", "restricted")
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            with pytest.raises(RouteBlocked) as blocked:
                await run_workflow(
                    gateway, "test task", primary=PRIMARY,
                    reviewer_backup=BACKUP, classification=classification,
                )
        assert blocked.value.reason == "data_policy"

    asyncio.run(run())


@pytest.mark.parametrize(
    ("fault", "reason", "recovers"),
    [(503, "upstream_unavailable", True), ("timeout", "timeout", True),
     (408, "timeout", True), (504, "timeout", True), (401, "authentication", False), (403, "authentication", False)],
)
def test_reviewer_routes_by_failure_and_records_attempts(
    fault: int | str, reason: str, recovers: bool
) -> None:
    from app.route_attempts import RouteAttempt

    calls: list[dict[str, object]] = []
    attempts: list[RouteAttempt] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        if len(calls) == 3:
            if fault == "timeout":
                raise httpx.ReadTimeout("simulated timeout", request=request)
            return httpx.Response(int(fault))
        return httpx.Response(200, json={"choices": [{"message": {"content": "mock"}}]})

    async def record(attempt: RouteAttempt) -> None:
        attempts.append(attempt)

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            if recovers:
                result = await run_workflow(
                    gateway, "task", primary=PRIMARY, reviewer_backup=BACKUP, record_attempt=record
                )
                assert result.steps[-1].fallback_reason == reason
            else:
                with pytest.raises(GatewayUnavailable):
                    await run_workflow(
                        gateway, "task", primary=PRIMARY, reviewer_backup=BACKUP,
                        record_attempt=record,
                    )

    asyncio.run(run())
    assert len(calls) == len(attempts) == (4 if recovers else 3)
    assert [(a.role_id, a.outcome, a.reason) for a in attempts[:3]] == [
        ("planner", "success", "completed"),
        ("executor", "success", "completed"),
        ("reviewer", "failed", reason),
    ]
    if recovers:
        assert calls[3] == calls[2] | {"model": "aether-mock-backup"}
        assert attempts[3].sequence == 2
        assert attempts[3].outcome == "success"

def test_workflow_resumes_after_committed_planner() -> None:
    called: list[str] = []
    dispatched: list[str] = []
    committed: list[list[str]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        role = body["messages"][0]["content"].split(":")[1]
        prior = json.loads(body["messages"][1]["content"])["prior"]
        assert prior[0]["output"] == "persisted plan"
        assert dispatched[-1] == role
        called.append(role)
        return httpx.Response(200, json={"choices": [{"message": {"content": role}}]})

    async def run() -> None:
        async def mark(role: str) -> None:
            dispatched.append(role)

        async def checkpoint(steps: list[AgentStep]) -> None:
            committed.append([step.role_id for step in steps])

        async with httpx.AsyncClient(
            base_url="http://gateway.test", transport=httpx.MockTransport(respond)
        ) as gateway:
            result = await run_workflow(
                gateway, "test task", primary=PRIMARY,
                initial_steps=[AgentStep(role_id="planner", output="persisted plan")],
                mark_dispatch=mark, checkpoint=checkpoint,
            )
        assert [step.role_id for step in result.steps] == ["planner", "executor", "reviewer"]

    asyncio.run(run())
    assert called == dispatched == ["executor", "reviewer"]
    assert committed == [["planner", "executor"], ["planner", "executor", "reviewer"]]
