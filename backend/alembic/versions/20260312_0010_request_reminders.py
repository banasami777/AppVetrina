"""add reminder_sent to product requests

Revision ID: 20260312_0010
Revises: 20260312_0009
Create Date: 2026-03-12 23:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260312_0010"
down_revision: str | None = "20260312_0009"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "product_requests",
        sa.Column("reminder_sent", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("product_requests", "reminder_sent")
