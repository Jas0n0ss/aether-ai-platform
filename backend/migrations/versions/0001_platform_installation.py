"""Create the installation marker used by API readiness."""

import sqlalchemy as sa
from alembic import op

revision = "0001_platform_installation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    installation = op.create_table(
        "platform_installation",
        sa.Column("id", sa.SmallInteger(), primary_key=True),
        sa.Column(
            "installed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("id = 1", name="platform_installation_singleton"),
    )
    op.bulk_insert(installation, [{"id": 1}])


def downgrade() -> None:
    op.drop_table("platform_installation")
