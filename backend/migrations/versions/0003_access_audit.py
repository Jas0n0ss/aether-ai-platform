"""Persist tenant access audit events."""

from alembic import op

revision = "0003_access_audit"
down_revision = "0002_tenant_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE access_audit (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            actor_subject text NOT NULL,
            tenant_id uuid REFERENCES tenants (id),
            action text NOT NULL CHECK (action IN ('tenant.list', 'project.list')),
            outcome text NOT NULL CHECK (outcome IN ('allowed', 'denied'))
        )
    """)
    op.execute("CREATE INDEX access_audit_tenant_time ON access_audit (tenant_id, occurred_at DESC)")
    op.execute("ALTER TABLE access_audit ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE access_audit FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY write_own_audit_events ON access_audit FOR INSERT TO aether_runtime
        WITH CHECK (
            actor_subject = current_setting('aether.subject', true)
            AND (
              tenant_id IS NULL
              OR (
                tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
                AND EXISTS (
                  SELECT 1 FROM tenant_memberships AS m WHERE m.tenant_id = access_audit.tenant_id
                )
              )
            )
        )
    """)
    op.execute("""
        CREATE POLICY tenant_admin_reads_audit ON access_audit FOR SELECT TO aether_runtime
        USING (
            tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND EXISTS (
              SELECT 1 FROM tenant_memberships AS m
              WHERE m.tenant_id = access_audit.tenant_id AND m.role IN ('owner', 'admin')
            )
        )
    """)
    op.execute("""
        GRANT SELECT, INSERT (actor_subject, tenant_id, action, outcome) ON access_audit
        TO aether_runtime
    """)


def downgrade() -> None:
    op.drop_table("access_audit")
