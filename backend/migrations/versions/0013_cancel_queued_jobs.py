"""Permit callers to cancel their own queued workflow jobs."""

from alembic import op

revision = "0013_cancel_queued_jobs"
down_revision = "0012_workflow_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE workflow_jobs DROP CONSTRAINT workflow_jobs_status_check")
    op.execute("""
        ALTER TABLE workflow_jobs ADD CONSTRAINT workflow_jobs_status_check
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'interrupted', 'cancelled'))
    """)
    op.execute("""
        CREATE POLICY cancel_own_queued_jobs ON workflow_jobs FOR UPDATE TO aether_runtime
        USING (
            status = 'queued'
            AND tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND actor_subject = current_setting('aether.subject', true)
            AND EXISTS (SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = workflow_jobs.tenant_id)
        )
        WITH CHECK (
            status = 'cancelled'
            AND tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND actor_subject = current_setting('aether.subject', true)
        )
    """)
    op.execute("GRANT UPDATE (status) ON workflow_jobs TO aether_runtime")


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE workflow_jobs IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM workflow_jobs WHERE status = 'cancelled') THEN
                RAISE EXCEPTION 'Cannot downgrade while cancelled workflow jobs exist';
            END IF;
        END $$;
    """)
    op.execute("REVOKE UPDATE (status) ON workflow_jobs FROM aether_runtime")
    op.execute("DROP POLICY cancel_own_queued_jobs ON workflow_jobs")
    op.execute("ALTER TABLE workflow_jobs DROP CONSTRAINT workflow_jobs_status_check")
    op.execute("""
        ALTER TABLE workflow_jobs ADD CONSTRAINT workflow_jobs_status_check
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'interrupted'))
    """)
