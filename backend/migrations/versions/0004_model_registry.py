"""Register mock model deployments with tenant-scoped reads."""

from alembic import op

revision = "0004_model_registry"
down_revision = "0003_access_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE model_deployments (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            id uuid NOT NULL DEFAULT gen_random_uuid(),
            name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
            provider_kind text NOT NULL CHECK (provider_kind = 'mock'),
            model_name text NOT NULL CHECK (model_name = 'aether-mock'),
            gateway_alias text NOT NULL CHECK (gateway_alias = 'aether-mock'),
            enabled boolean NOT NULL DEFAULT true,
            PRIMARY KEY (tenant_id, id),
            UNIQUE (tenant_id, name)
        )
    """)
    op.execute("ALTER TABLE model_deployments ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE model_deployments FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY tenant_reads_model_deployments ON model_deployments
        FOR SELECT TO aether_runtime
        USING (
            tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND EXISTS (
                SELECT 1 FROM tenant_memberships AS membership
                WHERE membership.tenant_id = model_deployments.tenant_id
            )
        )
    """)
    op.execute("GRANT SELECT ON model_deployments TO aether_runtime")


def downgrade() -> None:
    op.drop_table("model_deployments")
