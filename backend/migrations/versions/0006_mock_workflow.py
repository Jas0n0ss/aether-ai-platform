"""Persist completed mock workflow runs under tenant and caller isolation."""

from alembic import op

revision = "0006_mock_workflow"
down_revision = "0005_ollama_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE workflow_runs (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            id uuid NOT NULL,
            actor_subject text NOT NULL,
            result jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, id)
        )
    """)
    op.execute("ALTER TABLE workflow_runs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE workflow_runs FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY read_own_runs ON workflow_runs FOR SELECT TO aether_runtime
        USING (
            tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND actor_subject = current_setting('aether.subject', true)
            AND EXISTS (
                SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = workflow_runs.tenant_id
            )
        )
    """)
    op.execute("""
        CREATE POLICY insert_own_runs ON workflow_runs FOR INSERT TO aether_runtime
        WITH CHECK (
            tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND actor_subject = current_setting('aether.subject', true)
            AND EXISTS (
                SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = workflow_runs.tenant_id
                AND m.role IN ('owner', 'admin', 'member')
            )
        )
    """)
    op.execute("""
        GRANT SELECT, INSERT (tenant_id, id, actor_subject, result) ON workflow_runs TO aether_runtime
    """)


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE workflow_runs IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM workflow_runs) THEN
                RAISE EXCEPTION 'Cannot downgrade with stored workflow runs';
            END IF;
        END $$;
    """)
    op.drop_table("workflow_runs")
