"""add project quotas and session usage counters

Revision ID: 0006_quotas_usage
Revises: 0005_create_approvals
Create Date: 2026-12-15

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_quotas_usage"
down_revision: str | None = "0005_create_approvals"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.add_column(sa.Column("max_sessions", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("max_concurrent_sessions", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("max_tokens", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("max_cost_usd", sa.Float(), nullable=True))
    with op.batch_alter_table("sessions") as batch:
        batch.add_column(
            sa.Column(
                "prompt_tokens",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch.add_column(
            sa.Column(
                "completion_tokens",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch.add_column(
            sa.Column(
                "cost_usd",
                sa.Float(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("sessions") as batch:
        batch.drop_column("cost_usd")
        batch.drop_column("completion_tokens")
        batch.drop_column("prompt_tokens")
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("max_cost_usd")
        batch.drop_column("max_tokens")
        batch.drop_column("max_concurrent_sessions")
        batch.drop_column("max_sessions")
