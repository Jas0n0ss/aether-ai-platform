"""Reserve workflow submissions before any model call."""

from alembic import op

revision = "0010_workflow_idempotency"
down_revision = "0009_route_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE workflow_submissions (
            tenant_id uuid NOT NULL REFERENCES tenants (id),
            actor_subject text NOT NULL,
            key text NOT NULL CHECK (key ~ '^[A-Za-z0-9._:-]{1,128}$'),
            request_digest text NOT NULL CHECK (request_digest ~ '^[a-f0-9]{64}$'),
            run_id uuid NOT NULL,
            failure_status integer CHECK (failure_status BETWEEN 400 AND 599),
            failure_detail text,
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK ((failure_status IS NULL) = (failure_detail IS NULL)),
            PRIMARY KEY (tenant_id, actor_subject, key),
            UNIQUE (tenant_id, run_id)
        )
    """)
    op.execute("ALTER TABLE workflow_submissions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE workflow_submissions FORCE ROW LEVEL SECURITY")
    scope = """
        tenant_id = NULLIF(current_setting('aether.tenant_id', true), '')::uuid
        AND actor_subject = current_setting('aether.subject', true)
        AND EXISTS (
            SELECT 1 FROM tenant_memberships m
            WHERE m.tenant_id = workflow_submissions.tenant_id
            AND m.role IN ('owner', 'admin', 'member')
        )
    """
    for verb, predicate in (
        ("SELECT", f"USING ({scope})"),
        ("INSERT", f"WITH CHECK ({scope})"),
        ("UPDATE", f"USING ({scope}) WITH CHECK ({scope})"),
    ):
        op.execute(f"""
            CREATE POLICY {verb.lower()}_own_workflow_submissions ON workflow_submissions
            FOR {verb} TO aether_runtime {predicate}
        """)
    op.execute("""
        GRANT SELECT, INSERT (tenant_id, actor_subject, key, request_digest, run_id),
        UPDATE (failure_status, failure_detail) ON workflow_submissions TO aether_runtime
    """)


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE workflow_submissions IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM workflow_submissions) THEN
                RAISE EXCEPTION 'Cannot downgrade while workflow submission keys exist';
            END IF;
        END $$;
    """)
    op.drop_table("workflow_submissions")
