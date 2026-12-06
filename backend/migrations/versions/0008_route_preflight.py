"""Declare mock model limits and tenant data classification floors."""

from alembic import op

revision = "0008_route_preflight"
down_revision = "0007_mock_failover_alias"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE tenants ADD COLUMN data_classification text NOT NULL DEFAULT 'internal'
        CHECK (data_classification IN ('public', 'internal', 'confidential', 'restricted'))
    """)
    op.execute("""
        ALTER TABLE model_deployments
        ADD COLUMN context_tokens integer,
        ADD COLUMN max_output_tokens integer,
        ADD COLUMN max_classification text
    """)
    op.execute("""
        UPDATE model_deployments
        SET context_tokens = 16384, max_output_tokens = 32, max_classification = 'confidential'
        WHERE provider_kind = 'mock'
    """)
    op.execute("""
        ALTER TABLE model_deployments ADD CONSTRAINT model_deployments_preflight_limits CHECK (
            (context_tokens IS NULL AND max_output_tokens IS NULL AND max_classification IS NULL)
            OR (
                context_tokens IS NOT NULL AND max_output_tokens IS NOT NULL
                AND max_classification IS NOT NULL
                AND context_tokens > max_output_tokens AND max_output_tokens > 0
                AND max_classification IN ('public', 'internal', 'confidential')
            )
        )
    """)


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
            LOCK TABLE tenants, model_deployments IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM tenants WHERE data_classification <> 'internal')
            OR EXISTS (
                SELECT 1 FROM model_deployments WHERE
                (provider_kind = 'mock' AND ROW(context_tokens, max_output_tokens, max_classification)
                 IS DISTINCT FROM ROW(16384, 32, 'confidential'::text))
                OR (provider_kind <> 'mock' AND context_tokens IS NOT NULL)
            ) THEN
                RAISE EXCEPTION 'Cannot downgrade with configured route policies or limits';
            END IF;
        END $$;
    """)
    op.execute("ALTER TABLE model_deployments DROP CONSTRAINT model_deployments_preflight_limits")
    for column in ("max_classification", "max_output_tokens", "context_tokens"):
        op.drop_column("model_deployments", column)
    op.drop_column("tenants", "data_classification")
