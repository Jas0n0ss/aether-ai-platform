"""Persist sanitized routing attempts for successful and failed runs."""

from alembic import op

revision = "0009_route_attempts"
down_revision = "0008_route_preflight"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE route_attempts (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            run_id uuid NOT NULL,
            actor_subject text NOT NULL,
            role_id text NOT NULL CHECK (role_id IN ('planner', 'executor', 'reviewer')),
            role_version text NOT NULL,
            sequence integer NOT NULL CHECK (sequence BETWEEN 1 AND 2),
            model_alias text NOT NULL CHECK (model_alias IN ('aether-mock', 'aether-mock-backup')),
            outcome text NOT NULL CHECK (outcome IN ('success', 'skipped', 'failed')),
            reason text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, run_id, role_id, sequence)
        )
    """)
    op.execute("ALTER TABLE route_attempts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE route_attempts FORCE ROW LEVEL SECURITY")
    scope = """
        tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
        AND actor_subject = current_setting('aether.subject', true)
        AND EXISTS (
            SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = route_attempts.tenant_id
        )
    """
    op.execute(f"""
        CREATE POLICY read_own_route_attempts ON route_attempts FOR SELECT TO aether_runtime
        USING ({scope})
    """)
    op.execute(f"""
        CREATE POLICY insert_own_route_attempts ON route_attempts FOR INSERT TO aether_runtime
        WITH CHECK (
            {scope}
            AND EXISTS (
                SELECT 1 FROM tenant_memberships m WHERE m.tenant_id = route_attempts.tenant_id
                AND m.role IN ('owner', 'admin', 'member')
            )
        )
    """)
    op.execute("""
        GRANT SELECT, INSERT (
            tenant_id, run_id, actor_subject, role_id, role_version, sequence,
            model_alias, outcome, reason
        ) ON route_attempts TO aether_runtime
    """)


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE route_attempts IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM route_attempts) THEN
                RAISE EXCEPTION 'Cannot downgrade with stored route attempts';
            END IF;
        END $$;
    """)
    op.drop_table("route_attempts")
