"""Allow tenants to opt into the fixed backup mock alias."""

from alembic import op

revision = "0007_mock_failover_alias"
down_revision = "0006_mock_workflow"
branch_labels = None
depends_on = None

EXISTING = """
(provider_kind = 'mock' AND model_name = 'aether-mock' AND gateway_alias = 'aether-mock')
OR
(provider_kind = 'ollama' AND model_name ~ '^[A-Za-z0-9][A-Za-z0-9._/:-]{0,254}$'
 AND gateway_alias = 'aether-ollama')
"""


def upgrade() -> None:
    op.drop_constraint("model_deployments_provider_mapping", "model_deployments", type_="check")
    op.create_check_constraint(
        "model_deployments_provider_mapping", "model_deployments",
        EXISTING + """
        OR (provider_kind = 'mock' AND model_name = 'aether-mock-backup'
            AND gateway_alias = 'aether-mock-backup')
        """,
    )


def downgrade() -> None:
    # The transaction rolls back if any backup registrations still exist.
    op.drop_constraint("model_deployments_provider_mapping", "model_deployments", type_="check")
    op.create_check_constraint("model_deployments_provider_mapping", "model_deployments", EXISTING)
