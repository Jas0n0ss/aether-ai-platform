"""Permit the fixed local Ollama alias in the tenant model registry."""

from alembic import op

revision = "0005_ollama_registry"
down_revision = "0004_model_registry"
branch_labels = None
depends_on = None

MOCK_CONSTRAINTS = {
    "model_deployments_provider_kind_check": "provider_kind = 'mock'",
    "model_deployments_model_name_check": "model_name = 'aether-mock'",
    "model_deployments_gateway_alias_check": "gateway_alias = 'aether-mock'",
}


def upgrade() -> None:
    for name in MOCK_CONSTRAINTS:
        op.drop_constraint(name, "model_deployments", type_="check")
    op.create_check_constraint(
        "model_deployments_provider_mapping",
        "model_deployments",
        """
        (provider_kind = 'mock' AND model_name = 'aether-mock' AND gateway_alias = 'aether-mock')
        OR
        (provider_kind = 'ollama' AND model_name ~ '^[A-Za-z0-9][A-Za-z0-9._/:-]{0,254}$'
         AND gateway_alias = 'aether-ollama')
        """,
    )


def downgrade() -> None:
    # Existing Ollama rows prevent a downgrade. Leave them intact and abort
    # the transaction rather than deleting tenant configuration.
    for name, predicate in MOCK_CONSTRAINTS.items():
        op.create_check_constraint(name, "model_deployments", predicate)
    op.drop_constraint("model_deployments_provider_mapping", "model_deployments", type_="check")
