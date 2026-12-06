"""Add tenant and project membership with read policies."""

from alembic import op

revision = "0002_tenant_access"
down_revision = "0001_platform_installation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE tenants (
            id uuid PRIMARY KEY,
            name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200)
        )
    """)
    op.execute("""
        CREATE TABLE tenant_memberships (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            subject text NOT NULL CHECK (length(subject) BETWEEN 1 AND 255),
            role text NOT NULL CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
            PRIMARY KEY (tenant_id, subject)
        )
    """)
    op.execute("CREATE INDEX tenant_memberships_subject ON tenant_memberships (subject)")
    op.execute("""
        CREATE TABLE projects (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            id uuid NOT NULL,
            name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
            PRIMARY KEY (tenant_id, id)
        )
    """)
    op.execute("""
        CREATE TABLE project_memberships (
            tenant_id uuid NOT NULL,
            project_id uuid NOT NULL,
            subject text NOT NULL,
            PRIMARY KEY (tenant_id, project_id, subject),
            FOREIGN KEY (tenant_id, project_id) REFERENCES projects (tenant_id, id),
            FOREIGN KEY (tenant_id, subject) REFERENCES tenant_memberships (tenant_id, subject)
        )
    """)
    for table in ("tenants", "tenant_memberships", "projects", "project_memberships"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own_tenant_memberships ON tenant_memberships FOR SELECT TO aether_runtime
        USING (subject = current_setting('aether.subject', true))
    """)
    op.execute("""
        CREATE POLICY own_project_memberships ON project_memberships FOR SELECT TO aether_runtime
        USING (
            subject = current_setting('aether.subject', true)
            AND tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
        )
    """)
    op.execute("""
        CREATE POLICY visible_tenants ON tenants FOR SELECT TO aether_runtime
        USING (EXISTS (SELECT 1 FROM tenant_memberships AS m WHERE m.tenant_id = tenants.id))
    """)
    op.execute("""
        CREATE POLICY visible_projects ON projects FOR SELECT TO aether_runtime
        USING (
            tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
            AND EXISTS (
                SELECT 1 FROM tenant_memberships AS m
                WHERE m.tenant_id = projects.tenant_id
                  AND (
                      m.role IN ('owner', 'admin')
                      OR EXISTS (
                          SELECT 1 FROM project_memberships AS pm
                          WHERE pm.tenant_id = projects.tenant_id AND pm.project_id = projects.id
                      )
                  )
            )
        )
    """)
    op.execute("""
        GRANT USAGE ON SCHEMA public TO aether_runtime
    """)
    op.execute("""
        GRANT SELECT ON platform_installation, alembic_version, tenants, tenant_memberships,
        projects, project_memberships TO aether_runtime
    """)


def downgrade() -> None:
    op.execute("REVOKE SELECT ON platform_installation, alembic_version FROM aether_runtime")
    for table in ("project_memberships", "projects", "tenant_memberships", "tenants"):
        op.drop_table(table)
