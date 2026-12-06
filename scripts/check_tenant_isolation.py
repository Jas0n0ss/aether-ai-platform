"""Exercise the API and PostgreSQL against a disposable, migrated Compose database."""

import asyncio
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key
from fastapi.testclient import TestClient
from pydantic import AnyHttpUrl, SecretStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from app.main import create_app
from app.settings import Settings
from app.worker import execute_job

ISSUER = "http://identity.test/realms/aether"
KEY = generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
PUBLIC.update({"kid": "isolation-test", "alg": "RS256", "use": "sig"})


def credentials(subject: str) -> dict[str, str]:
    now = int(time.time())
    token = jwt.encode(
        {"sub": subject, "iss": ISSUER, "aud": "aether-api", "iat": now,
         "exp": now + 120, "typ": "Bearer"},
        KEY, algorithm="RS256", headers={"kid": "isolation-test"},
    )
    return {"Authorization": f"Bearer {token}"}


async def seed(owner_url: str, a: dict, b: dict, failover: bool) -> None:
    engine = create_async_engine(owner_url)
    try:
        async with engine.begin() as conn:
            for row in (a, b):
                await conn.execute(text("INSERT INTO tenants VALUES (:tenant, :subject)"), row)
                await conn.execute(text("""
                    INSERT INTO tenant_memberships VALUES (:tenant, :subject, :role)
                """), row)
                await conn.execute(text("INSERT INTO projects VALUES (:tenant, :project, 'work')"), row)
                await conn.execute(text("""
                    INSERT INTO model_deployments (
                        tenant_id, id, name, provider_kind, model_name, gateway_alias,
                        context_tokens, max_output_tokens, max_classification
                    ) VALUES (
                        :tenant, :deployment, :subject, 'mock', 'aether-mock', 'aether-mock',
                        16384, 32, 'confidential'
                    )
                """), row)
            await conn.execute(text("""
                INSERT INTO model_deployments (
                    tenant_id, id, name, provider_kind, model_name, gateway_alias
                ) VALUES (
                    :tenant, :ollama, 'Local Ollama', 'ollama',
                    'qwen2.5-coder:14b', 'aether-ollama'
                )
            """), a)
            if failover:
                await conn.execute(text("""
                    INSERT INTO model_deployments (
                        tenant_id, id, name, provider_kind, model_name, gateway_alias,
                        context_tokens, max_output_tokens, max_classification
                    ) VALUES (
                        :tenant, :backup, 'Backup mock', 'mock',
                        'aether-mock-backup', 'aether-mock-backup', 16384, 32, 'confidential'
                    )
                """), a)
            try:
                async with conn.begin_nested():
                    await conn.execute(text("""
                        INSERT INTO model_deployments (
                            tenant_id, name, provider_kind, model_name, gateway_alias
                        ) VALUES (
                            :tenant, 'Invalid alias', 'ollama',
                            'qwen2.5-coder:14b', 'aether-mock'
                        )
                    """), a)
            except IntegrityError:
                pass
            else:
                raise AssertionError("Registry accepted an invalid Ollama gateway alias")
            await conn.execute(text("INSERT INTO projects VALUES (:tenant, :extra, 'unshared')"), a)
            await conn.execute(text("""
                INSERT INTO project_memberships VALUES (:tenant, :project, :subject)
            """), a)
    finally:
        await engine.dispose()


async def verify_rls(runtime_url: str, a: dict, b: dict, failover: bool) -> None:
    engine = create_async_engine(runtime_url, pool_size=1, max_overflow=0)
    try:
        async with engine.begin() as conn:
            role = (await conn.execute(text("""
                SELECT rolname, rolsuper, rolbypassrls,
                    has_table_privilege(current_user, 'projects', 'INSERT'),
                    has_table_privilege(current_user, 'model_deployments', 'INSERT')
                FROM pg_roles WHERE rolname = current_user
            """))).one()
            assert tuple(role) == ("aether_runtime", False, False, False, False)
            await conn.execute(text("SELECT set_config('aether.subject', :subject, true)"), a)
            await conn.execute(
                text("SELECT set_config('aether.tenant_id', :scope, true)"),
                {"scope": str(b["tenant"])},
            )
            assert (await conn.execute(text("SELECT id FROM tenants"))).scalars().all() == [
                a["tenant"]
            ]
            assert (await conn.execute(text("SELECT id FROM projects"))).all() == []
            assert (await conn.execute(text("SELECT id FROM model_deployments"))).all() == []
            await conn.execute(
                text("SELECT set_config('aether.tenant_id', :scope, true)"),
                {"scope": str(a["tenant"])},
            )
            expected = {a["deployment"], a["ollama"]}
            if failover:
                expected.add(a["backup"])
            assert set((await conn.execute(text("SELECT id FROM model_deployments"))).scalars()) == expected
        async with engine.begin() as conn:
            for table in ("tenants", "tenant_memberships", "projects", "project_memberships", "model_deployments", "workflow_runs"):
                assert (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0
    finally:
        await engine.dispose()


async def verify_saved_failover(owner_url: str, a: dict, b: dict) -> None:
    engine = create_async_engine(owner_url)
    try:
        async with engine.connect() as conn:
            rows = (await conn.execute(text("""
                SELECT tenant_id, result FROM workflow_runs
                WHERE tenant_id IN (:tenant_a, :tenant_b)
            """), {"tenant_a": a["tenant"], "tenant_b": b["tenant"]})).all()
            assert len(rows) == 1 and rows[0].tenant_id == a["tenant"]
            reviews = [step for step in rows[0].result["steps"] if step["role_id"] == "reviewer"]
            assert len(reviews) == 1 and reviews[0]["model_alias"] == "aether-mock-backup"
    finally:
        await engine.dispose()


async def change_backup_policy(
    owner_url: str, a: dict, context_tokens: int, max_classification: str
) -> None:
    engine = create_async_engine(owner_url)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("""
                UPDATE tenants SET data_classification = 'confidential' WHERE id = :tenant
            """), a)
            await conn.execute(text("""
                UPDATE model_deployments
                SET context_tokens = :context, max_classification = :classification
                WHERE tenant_id = :tenant AND id = :backup
            """), a | {"context": context_tokens, "classification": max_classification})
    finally:
        await engine.dispose()


def verify_concurrent_submissions(settings: Settings, identity: httpx.MockTransport, a: dict, b: dict) -> None:
    entered, release = Event(), Event()
    calls: list[str] = []

    async def gateway(request: httpx.Request) -> httpx.Response:
        role = json.loads(request.content)["messages"][0]["content"].split(":")[1]
        calls.append(role)
        if len(calls) == 1:
            entered.set()
            assert await asyncio.to_thread(release.wait, 8), "duplicate did not return in time"
        async with httpx.AsyncClient(
            base_url=str(settings.gateway_url), timeout=5, trust_env=False,
        ) as upstream:
            return await upstream.post(request.url.path, content=request.content, headers=request.headers)

    headers = credentials(a["subject"]) | {"Idempotency-Key": str(uuid4())}
    path = f"/api/v1/tenants/{a['tenant']}/mock-runs"
    task = {"task": "Prove concurrent submissions execute once"}
    with TestClient(create_app(
        settings, gateway_transport=httpx.MockTransport(gateway), identity_transport=identity,
    )) as client, ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(client.post, path, headers=headers, json=task)
        try:
            assert entered.wait(8), "first request never reached the gateway"
            pending = executor.submit(client.post, path, headers=headers, json=task).result(8)
            assert pending.status_code == 409, pending.text
            assert pending.headers["Retry-After"] == "1"
            mismatch = client.post(path, headers=headers, json={"task": "Different request"})
            assert mismatch.status_code == 409
            assert "different request" in mismatch.json()["detail"]
            unauthorized = client.post(path, headers=credentials(b["subject"]) | {
                "Idempotency-Key": headers["Idempotency-Key"],
            }, json=task)
            assert unauthorized.status_code == 404 and "X-Aether-Run-Id" not in unauthorized.headers
        finally:
            release.set()
        original = first.result(8)
        assert original.status_code == 201, original.text
        assert pending.headers["X-Aether-Run-Id"] == original.json()["id"]
        replay = client.post(path, headers=headers, json={"classification": "internal", **task})
        assert replay.status_code == 201 and replay.json() == original.json()
        attempts = client.get(f"{path}/{original.json()['id']}/attempts", headers=headers)
        assert attempts.status_code == 200 and len(attempts.json()) == 3
        assert calls == ["planner", "executor", "reviewer"], calls

        blocked_headers = credentials(a["subject"]) | {"Idempotency-Key": str(uuid4())}
        blocked_task = {"task": "Restricted input must not be sent", "classification": "restricted"}
        blocked = client.post(path, headers=blocked_headers, json=blocked_task)
        blocked_again = client.post(path, headers=blocked_headers, json=blocked_task)
        assert blocked.status_code == blocked_again.status_code == 403
        assert blocked.headers["X-Aether-Run-Id"] == blocked_again.headers["X-Aether-Run-Id"]
        assert calls == ["planner", "executor", "reviewer"]
    print("PASS: overlapping same-key requests ran exactly one Planner/Executor/Reviewer")


def verify_background_queue(client: TestClient, a: dict, b: dict) -> None:
    path = f"/api/v1/tenants/{a['tenant']}/jobs"
    headers = credentials(a["subject"]) | {"Idempotency-Key": str(uuid4())}
    task = {"task": "Verify durable background execution"}
    with ThreadPoolExecutor(max_workers=2) as executor:
        requests = [
            executor.submit(client.post, path, headers=headers, json=task)
            for _ in range(2)
        ]
        first, second = [request.result(10) for request in requests]
    assert first.status_code == second.status_code == 202
    job_id = first.json()["id"]
    assert second.json()["id"] == job_id
    assert client.post(path, headers=headers, json={"task": "Mismatch"}).status_code == 409
    assert client.get(f"{path}/{job_id}", headers=credentials(b["subject"])).status_code == 404
    assert client.get(path, headers=credentials(b["subject"])).status_code == 404
    assert client.post(path, headers=headers, json=task).json()["id"] == job_id
    for _ in range(100):
        status = client.get(f"{path}/{job_id}", headers=headers).json()
        if status["status"] not in ("queued", "running"):
            break
        time.sleep(0.2)
    assert status["status"] == "succeeded", status
    runs = f"/api/v1/tenants/{a['tenant']}/mock-runs/{job_id}"
    run = client.get(runs, headers=headers)
    assert run.status_code == 200
    assert [step["role_id"] for step in run.json()["steps"]] == ["planner", "executor", "reviewer"]
    attempts = client.get(f"{runs}/attempts", headers=headers)
    assert len(attempts.json()) == 3
    assert [job["id"] for job in client.get(path, headers=headers).json()] == [job_id]
    print("PASS: concurrent background submission, tenant isolation, and exactly three model attempts")


async def verify_queued_cancel(client: TestClient, owner_url: str, a: dict, b: dict) -> None:
    owner = create_async_engine(owner_url)
    worker = create_async_engine(os.environ["AETHER_TEST_WORKER_URL"])
    gateway_calls: list[httpx.Request] = []

    async def count_call(request: httpx.Request) -> None:
        gateway_calls.append(request)

    try:
        async with httpx.AsyncClient(
            base_url=os.environ["AETHER_GATEWAY_URL"],
            headers={"Authorization": f"Bearer {os.environ['AETHER_GATEWAY_KEY']}"},
            timeout=5, trust_env=False, event_hooks={"request": [count_call]},
        ) as gateway:
            for first in ("cancelled", "running"):
                gateway_calls.clear()
                job_id = uuid4()
                params = {"id": job_id, "tenant": a["tenant"], "actor": a["subject"],
                          "key": str(job_id)}
                jobs_path = f"/api/v1/tenants/{a['tenant']}/jobs"
                cancel_path = f"{jobs_path}/{job_id}/cancel"
                auth = credentials(a["subject"])
                async with owner.begin() as advisory:
                    # Reserve the fixture for the worker invocation below while the real
                    # Compose worker continues to pick up unrelated tasks.
                    await advisory.execute(text("""
                        SELECT pg_advisory_xact_lock(hashtextextended(CAST(:id AS text), 9354))
                    """), {"id": str(job_id)})
                    async with owner.begin() as seed_conn:
                        await seed_conn.execute(text("""
                            INSERT INTO workflow_jobs (id, tenant_id, actor_subject, key, payload)
                            VALUES (:id, :tenant, :actor, :key,
                                '{"task": "Cancellation race", "classification": "internal", "model": "mock"}')
                        """), params)
                    for tenant in (a["tenant"], b["tenant"]):
                        denied = await asyncio.to_thread(
                            client.post, f"/api/v1/tenants/{tenant}/jobs/{job_id}/cancel",
                            headers=credentials(b["subject"]),
                        )
                        assert denied.status_code == 404
                    async with owner.begin() as row_lock:
                        await row_lock.execute(
                            text("SELECT id FROM workflow_jobs WHERE id = :id FOR UPDATE"), params,
                        )
                        pending = {}
                        for state in (first, "running" if first == "cancelled" else "cancelled"):
                            if state == "cancelled":
                                pending[state] = asyncio.create_task(asyncio.to_thread(
                                    client.post, cancel_path, headers=auth,
                                ))
                            else:
                                pending[state] = asyncio.create_task(
                                    execute_job(worker, gateway, None, job_id),
                                )
                            # Establish waiter order independently of thread scheduling.
                            for _ in range(100):
                                await advisory.execute(text("SELECT pg_stat_clear_snapshot()"))
                                waiting = await advisory.scalar(text("""
                                    SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE
                                        wait_event_type = 'Lock' AND query LIKE :statement)
                                """), {"statement": f"%UPDATE workflow_jobs SET status = '{state}'%"})
                                if waiting:
                                    break
                                await asyncio.sleep(0.02)
                            assert waiting, f"{state} did not contend for the job row"
                    response = await pending["cancelled"]
                    await pending["running"]
                    expected = "cancelled" if first == "cancelled" else "succeeded"
                    assert response.status_code == (200 if first == "cancelled" else 409)
                    assert client.get(f"{jobs_path}/{job_id}", headers=auth).json()["status"] == expected
                    replay = client.post(cancel_path, headers=auth)
                    assert replay.status_code == response.status_code
                    attempts = client.get(
                        f"/api/v1/tenants/{a['tenant']}/mock-runs/{job_id}/attempts", headers=auth,
                    )
                    if first == "cancelled":
                        assert replay.json()["status"] == "cancelled"
                        assert attempts.status_code == 404 and not gateway_calls
                        assert client.post(
                            jobs_path, headers=auth | {"Idempotency-Key": str(job_id)},
                            json={"task": "Cancellation race"},
                        ).json()["status"] == "cancelled"
                    else:
                        assert attempts.status_code == 200
                        assert len(attempts.json()) == len(gateway_calls) == 3
        print("PASS: both queued-cancellation race orders, zero cancelled calls, and cross-tenant 404")
    finally:
        await worker.dispose()
        await owner.dispose()


def main() -> None:
    a = {"tenant": uuid4(), "project": uuid4(), "extra": uuid4(), "deployment": uuid4(), "ollama": uuid4(), "backup": uuid4(),
         "subject": f"member-{uuid4()}", "role": "member"}
    b = {"tenant": uuid4(), "project": uuid4(), "deployment": uuid4(), "subject": f"owner-{uuid4()}", "role": "owner"}
    settings = Settings(
        database_url=SecretStr(os.environ["AETHER_DATABASE_URL"]),
        redis_url=SecretStr("redis://localhost"),
        gateway_url=AnyHttpUrl(os.environ["AETHER_GATEWAY_URL"]),
        gateway_key=SecretStr(os.environ["AETHER_GATEWAY_KEY"]),
        oidc_issuer=AnyHttpUrl(ISSUER),
        oidc_jwks_url=AnyHttpUrl(f"{ISSUER}/certs"),
    )
    failover = os.getenv("AETHER_TEST_FAILOVER") == "1"
    fault_reason = os.getenv("AETHER_TEST_FAILOVER_REASON", "rate_limit")
    owner_url = os.environ["AETHER_TEST_OWNER_URL"]
    asyncio.run(seed(owner_url, a, b, failover))
    asyncio.run(verify_rls(settings.database_url.get_secret_value(), a, b, failover))
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json={"keys": [PUBLIC]}))
    with TestClient(create_app(settings, identity_transport=transport)) as client:
        assert client.get("/api/v1/tenants").status_code == 401
        assert client.get(f"/api/v1/tenants/{a['tenant']}/models").status_code == 401
        for current, other in ((a, b), (b, a)):
            headers = credentials(current["subject"])
            response = client.get("/api/v1/tenants", headers=headers)
            assert response.status_code == 200, response.text
            assert [row["id"] for row in response.json()] == [str(current["tenant"])]
            response = client.get(f"/api/v1/tenants/{current['tenant']}/projects", headers=headers)
            assert response.status_code == 200, response.text
            assert [row["id"] for row in response.json()] == [str(current["project"])]
            assert client.get(
                f"/api/v1/tenants/{other['tenant']}/projects", headers=headers,
            ).status_code == 404
            response = client.get(f"/api/v1/tenants/{current['tenant']}/models", headers=headers)
            assert response.status_code == 200, response.text
            expected = [{
                "id": str(current["deployment"]),
                "name": current["subject"],
                "provider_kind": "mock",
                "model_name": "aether-mock",
                "gateway_alias": "aether-mock",
                "enabled": True,
            }]
            expected[0].update(context_tokens=16384, max_output_tokens=32,
                               max_classification="confidential")
            if current is a:
                expected.append({
                    "id": str(a["ollama"]),
                    "name": "Local Ollama",
                    "provider_kind": "ollama",
                    "model_name": "qwen2.5-coder:14b",
                    "gateway_alias": "aether-ollama",
                    "enabled": True,
                    "context_tokens": None,
                    "max_output_tokens": None,
                    "max_classification": None,
                })
            if current is a and failover:
                expected.append({
                    "id": str(a["backup"]), "name": "Backup mock", "provider_kind": "mock",
                    "model_name": "aether-mock-backup", "gateway_alias": "aether-mock-backup",
                    "enabled": True,
                    "context_tokens": 16384,
                    "max_output_tokens": 32,
                    "max_classification": "confidential",
                })
            assert sorted(response.json(), key=lambda row: row["id"]) == sorted(
                expected, key=lambda row: row["id"]
            )
            forbidden = client.get(f"/api/v1/tenants/{other['tenant']}/models", headers=headers)
            missing = client.get(f"/api/v1/tenants/{uuid4()}/models", headers=headers)
            assert forbidden.status_code == missing.status_code == 404
            assert forbidden.json() == missing.json()
        base = f"/api/v1/tenants/{a['tenant']}/mock-runs"
        headers = credentials(a["subject"])
        assert client.post(base, json={"task": "Validate the workflow"}).status_code == 401
        assert client.post(base, headers=credentials(b["subject"]), json={"task": "Blocked"}).status_code == 404
        assert client.post(base, headers=headers, json={"task": "   "}).status_code == 422
        response = client.post(base, headers=headers, json={"task": "Validate the workflow"})
        if failover and fault_reason == "authentication":
            assert response.status_code == 502, response.text
            run_url = f"{base}/{response.headers['X-Aether-Run-Id']}"
            attempts = client.get(f"{run_url}/attempts", headers=headers)
            assert attempts.status_code == 200, attempts.text
            assert [item["reason"] for item in attempts.json()] == [
                "completed", "completed", "authentication",
            ]
            assert all(item["model_alias"] == "aether-mock" for item in attempts.json())
            assert client.get(run_url, headers=headers).status_code == 404
            assert client.get(
                f"{run_url}/attempts", headers=credentials(b["subject"]),
            ).status_code == 404
            print("PASS: gateway authentication failure stopped without backup and was recorded")
            return
        assert response.status_code == 201, response.text
        run = response.json()
        assert run["workflow_version"] == "1"
        assert [(step["role_id"], step["role_version"], step["output"]) for step in run["steps"]] == [
            ("planner", "1", "Mock plan: outline the requested work."),
            ("executor", "1", "Mock execution: produce the planned result."),
            ("reviewer", "1", "Mock review: verify the result against the task."),
        ]
        assert client.get(f"{base}/{run['id']}", headers=headers).json() == run
        recent = client.get(base, headers=headers)
        assert recent.status_code == 200 and recent.json()[0]["id"] == run["id"]
        assert client.get(base, headers=credentials(b["subject"])).status_code == 404
        assert client.get(
            f"/api/v1/tenants/{b['tenant']}/mock-runs", headers=credentials(b["subject"])
        ).json() == []
        assert run["steps"][2]["model_alias"] == (
            "aether-mock-backup" if failover else "aether-mock"
        )
        assert run["steps"][2]["fallback_reason"] == (fault_reason if failover else None)
        attempts = client.get(f"{base}/{run['id']}/attempts", headers=headers)
        assert attempts.status_code == 200, attempts.text
        assert [item["reason"] for item in attempts.json()] == (
            ["completed", "completed", fault_reason, "completed"] if failover
            else ["completed", "completed", "completed"]
        )
        assert client.get(
            f"{base}/{run['id']}/attempts", headers=credentials(b["subject"]),
        ).status_code == 404
        if failover:
            response = client.post(
                f"/api/v1/tenants/{b['tenant']}/mock-runs",
                headers=credentials(b["subject"]), json={"task": "No backup configured"},
            )
            assert response.status_code == (504 if fault_reason == "timeout" else 502), response.text
            asyncio.run(change_backup_policy(owner_url, a, 80, "confidential"))
            small = client.post(base, headers=headers, json={"task": "Backup cannot fit"})
            assert small.status_code == 422, small.text
            assert small.json()["detail"] == "No eligible model can fit the workflow step"
            asyncio.run(change_backup_policy(owner_url, a, 16384, "internal"))
            denied = client.post(
                base, headers=headers,
                json={"task": "Cannot lower tenant policy", "classification": "public"},
            )
            assert denied.status_code == 403, denied.text
            assert denied.json()["detail"] == "No eligible model under the data policy"
            for rejected, reason in ((small, "context_limit"), (denied, "data_policy")):
                denied_run = f"{base}/{rejected.headers['X-Aether-Run-Id']}"
                rejected_attempts = client.get(f"{denied_run}/attempts", headers=headers)
                assert rejected_attempts.status_code == 200
                last = rejected_attempts.json()[-1]
                assert (last["model_alias"], last["outcome"], last["reason"]) == (
                    "aether-mock-backup", "skipped", reason,
                )
                assert client.get(denied_run, headers=headers).status_code == 404
        assert client.get(f"{base}/{run['id']}", headers=credentials(b["subject"])).status_code == 404
        other_base = f"/api/v1/tenants/{b['tenant']}/mock-runs"
        assert client.get(
            f"{other_base}/{run['id']}", headers=credentials(b["subject"])
        ).status_code == 404
        if not failover:
            verify_background_queue(client, a, b)
            if os.getenv("AETHER_TEST_WORKER_URL"):
                asyncio.run(verify_queued_cancel(client, owner_url, a, b))
        audit = client.get(f"/api/v1/tenants/{b['tenant']}/audit", headers=credentials(b["subject"]))
        assert audit.status_code == 200
        assert [(e["action"], e["actor_subject"], e["outcome"]) for e in audit.json()] == [
            ("project.list", b["subject"], "allowed")
        ]
        assert client.get(
            f"/api/v1/tenants/{a['tenant']}/audit", headers=credentials(a["subject"]),
        ).status_code == 404
        assert client.get(
            f"/api/v1/tenants/{a['tenant']}/audit", headers=credentials(b["subject"]),
        ).status_code == 404
    if not failover:
        verify_concurrent_submissions(settings, transport, a, b)
    if failover:
        asyncio.run(verify_saved_failover(owner_url, a, b))
        print(f"PASS: LiteLLM {fault_reason}, tenant-eligible backup, and one persisted review")
    print("PASS: two signed identities, project and mock/Ollama model isolation, pooled RLS, and scoped access audit, and persisted LangGraph mock workflow")


if __name__ == "__main__":
    main()
