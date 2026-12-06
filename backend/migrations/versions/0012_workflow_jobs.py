"""Add a durable workflow queue and an isolated dispatcher login."""

import os
import re

from alembic import op

revision = "0012_workflow_jobs"
down_revision = "0011_local_workflow_alias"
branch_labels = None
depends_on = None


def upgrade() -> None:
    password = os.environ.get("AETHER_WORKER_DB_PASSWORD", "")
    if not re.fullmatch(r"[0-9a-f]{48}", password):
        raise RuntimeError("Run make init to provision the worker database credential")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'aether_worker') THEN
                CREATE ROLE aether_worker LOGIN NOSUPERUSER NOBYPASSRLS;
            END IF;
        END $$;
    """)
    op.execute(f"ALTER ROLE aether_worker PASSWORD '{password}'")
    op.execute("GRANT aether_runtime TO aether_worker")
    op.execute("""
        CREATE TABLE workflow_jobs (
            id uuid PRIMARY KEY,
            tenant_id uuid NOT NULL REFERENCES tenants(id),
            actor_subject text NOT NULL,
            key text NOT NULL CHECK (key ~ '^[A-Za-z0-9._:-]{1,128}$'),
            payload jsonb NOT NULL,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'interrupted')),
            steps jsonb NOT NULL DEFAULT '[]'::jsonb,
            dispatched_role text CHECK (dispatched_role IN ('planner', 'executor', 'reviewer')),
            detail text,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, actor_subject, key)
        )
    """)
    op.execute("""
        CREATE INDEX workflow_jobs_ready ON workflow_jobs (created_at, id)
            WHERE status IN ('queued', 'running')
    """)
    op.execute("""
        CREATE INDEX workflow_jobs_actor ON workflow_jobs
            (tenant_id, actor_subject, created_at DESC, id DESC)
    """)
    op.execute("ALTER TABLE workflow_jobs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE workflow_jobs FORCE ROW LEVEL SECURITY")
    scope = """
        tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
        AND actor_subject = current_setting('aether.subject', true)
        AND EXISTS (SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = workflow_jobs.tenant_id)
    """
    op.execute(f"""
        CREATE POLICY own_jobs ON workflow_jobs FOR SELECT TO aether_runtime USING ({scope})
    """)
    op.execute(f"""
        CREATE POLICY submit_job ON workflow_jobs FOR INSERT TO aether_runtime
        WITH CHECK ({scope} AND EXISTS (
            SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = workflow_jobs.tenant_id
            AND m.role IN ('owner', 'admin', 'member')
        ))
    """)
    op.execute("CREATE POLICY dispatch_jobs ON workflow_jobs FOR SELECT TO aether_worker USING (true)")
    op.execute("""
        CREATE POLICY maintain_jobs ON workflow_jobs FOR UPDATE TO aether_worker
        USING (status IN ('queued', 'running')) WITH CHECK (true)
    """)
    op.execute("""
        GRANT SELECT, INSERT (id, tenant_id, actor_subject, key, payload)
        ON workflow_jobs TO aether_runtime
    """)
    op.execute("GRANT UPDATE (status, steps, dispatched_role, detail) ON workflow_jobs TO aether_worker")


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE workflow_jobs IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM workflow_jobs) THEN
                RAISE EXCEPTION 'Cannot downgrade while background workflow jobs exist';
            END IF;
        END $$;
    """)
    op.drop_table("workflow_jobs")
    op.execute("REVOKE aether_runtime FROM aether_worker")
    op.execute("DROP ROLE aether_worker")
