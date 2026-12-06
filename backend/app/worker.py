"""Execute durable jobs while holding a PostgreSQL lock for each run."""

import asyncio
import logging
import signal
from uuid import UUID

import httpx
from fastapi import HTTPException
from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.route_attempts import RoleId
from app.settings import Settings
from app.workflow_execution import execute_workflow
from app.workflows import AgentStep, WorkflowInput, WorkflowRun, get_run, save_run

logger = logging.getLogger(__name__)
steps_adapter = TypeAdapter(list[AgentStep])


async def execute_job(
    engine: AsyncEngine, gateway: httpx.AsyncClient, ollama_model: str | None, job_id: UUID,
) -> None:
    async with engine.begin() as connection:
        job = (await connection.execute(text("""
            UPDATE workflow_jobs SET status = 'running'
            WHERE id = :id AND status IN ('queued', 'running')
            RETURNING tenant_id, actor_subject, payload, steps, dispatched_role
        """), {"id": job_id})).mappings().one_or_none()
        if job is None:
            return
        if job["dispatched_role"] is not None:
            await connection.execute(text("""
                UPDATE workflow_jobs SET status = 'interrupted', detail = :detail
                WHERE id = :id
            """), {"id": job_id, "detail": "The worker stopped during a model call. "
                    "Its outcome is unknown. Submit a new task if you want to run it again."})
            return

    async def mark_dispatch(role: RoleId) -> None:
        async with engine.begin() as connection:
            updated = await connection.scalar(text("""
                UPDATE workflow_jobs SET dispatched_role = :role
                WHERE id = :id AND status = 'running' AND dispatched_role IS NULL
                RETURNING id
            """), {"id": job_id, "role": role})
            if updated is None:
                raise RuntimeError("Workflow dispatch state changed")

    async def checkpoint(steps: list[AgentStep]) -> None:
        async with engine.begin() as connection:
            updated = await connection.scalar(text("""
                UPDATE workflow_jobs SET steps = CAST(:steps AS jsonb), dispatched_role = NULL
                WHERE id = :id AND status = 'running' AND dispatched_role = :role
                RETURNING id
            """), {"id": job_id, "steps": steps_adapter.dump_json(steps).decode(),
                   "role": steps[-1].role_id})
            if updated is None:
                raise RuntimeError("Workflow checkpoint state changed")

    subject = job["actor_subject"]
    tenant_id = job["tenant_id"]
    status, detail = "succeeded", None
    try:
        steps = steps_adapter.validate_python(job["steps"])
        if len(steps) == 3:
            # No external calls are needed if all role outputs were committed.
            run = WorkflowRun(id=job_id, steps=steps)
        else:
            run = await execute_workflow(
                engine, gateway, subject, tenant_id, job_id,
                WorkflowInput.model_validate(job["payload"]), ollama_model,
                steps=steps, mark_dispatch=mark_dispatch, checkpoint=checkpoint,
            )
        if await get_run(engine, subject, tenant_id, job_id) is None:
            await save_run(engine, subject, tenant_id, run)
    except HTTPException as error:
        status, detail = "failed", str(error.detail)
    async with engine.begin() as connection:
        await connection.execute(text("""
            UPDATE workflow_jobs SET status = :status, detail = :detail, dispatched_role = NULL
            WHERE id = :id AND status = 'running'
        """), {"id": job_id, "status": status, "detail": detail})


async def run_next(
    engine: AsyncEngine, gateway: httpx.AsyncClient, ollama_model: str | None,
) -> bool:
    async with engine.begin() as lock:
        candidates = await lock.scalars(text("""
            SELECT id FROM workflow_jobs WHERE status IN ('queued', 'running')
            ORDER BY created_at, id LIMIT 32
        """))
        for job_id in candidates:
            acquired = await lock.scalar(text("""
                SELECT pg_try_advisory_xact_lock(hashtextextended(CAST(:id AS text), 9354))
            """), {"id": str(job_id)})
            if acquired:
                await execute_job(engine, gateway, ollama_model, job_id)
                return True
    return False


async def main() -> None:
    config = Settings()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    engine = create_async_engine(
        config.database_url.get_secret_value(), pool_pre_ping=True,
        connect_args={"timeout": 3, "command_timeout": 5},
    )
    ollama_model = (config.ollama_model or "").removeprefix("ollama_chat/") or None
    try:
        async with httpx.AsyncClient(
            base_url=str(config.gateway_url),
            headers={"Authorization": f"Bearer {config.gateway_key.get_secret_value()}"},
            timeout=5.0,
            trust_env=False,
        ) as gateway:
            while not stop.is_set():
                try:
                    if await run_next(engine, gateway, ollama_model):
                        continue
                except (SQLAlchemyError, OSError, TimeoutError):
                    logger.warning("The workflow worker could not access PostgreSQL.")
                try:
                    await asyncio.wait_for(stop.wait(), timeout=1)
                except TimeoutError:
                    pass
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
