"""Allow route traces for the fixed local Ollama alias."""

from alembic import op

revision = "0011_local_workflow_alias"
down_revision = "0010_workflow_idempotency"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("route_attempts_model_alias_check", "route_attempts", type_="check")
    op.create_check_constraint(
        "route_attempts_model_alias_check", "route_attempts",
        "model_alias IN ('aether-mock', 'aether-mock-backup', 'aether-ollama')",
    )


def downgrade() -> None:
    op.drop_constraint("route_attempts_model_alias_check", "route_attempts", type_="check")
    op.create_check_constraint(
        "route_attempts_model_alias_check", "route_attempts",
        "model_alias IN ('aether-mock', 'aether-mock-backup')",
    )
