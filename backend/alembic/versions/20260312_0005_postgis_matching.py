"""enable postgis for matching

Revision ID: 20260312_0005
Revises: 20260312_0004
Create Date: 2026-03-12 16:00:00
"""

from collections.abc import Sequence

from alembic import op


revision: str = "20260312_0005"
down_revision: str | None = "20260312_0004"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    pass
