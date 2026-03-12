"""extend shop profile

Revision ID: 20260312_0003
Revises: 20260312_0002
Create Date: 2026-03-12 14:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260312_0003"
down_revision: str | None = "20260312_0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("shops", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("shops", sa.Column("zip_code", sa.String(length=10), nullable=True))
    op.add_column("shops", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("shops", sa.Column("longitude", sa.Float(), nullable=True))
    op.add_column("shops", sa.Column("phone", sa.String(length=20), nullable=True))
    op.add_column("shops", sa.Column("logo_url", sa.String(length=500), nullable=True))
    op.add_column("shops", sa.Column("opening_hours", sa.JSON(), nullable=True))
    op.add_column("shops", sa.Column("avg_response_minutes", sa.Float(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("total_requests", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("total_confirmed", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("total_completed", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("rating_avg", sa.Float(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("rating_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("shops", sa.Column("fcm_token", sa.String(length=500), nullable=True))
    op.add_column("shops", sa.Column("notification_email", sa.Boolean(), nullable=False, server_default="true"))
    op.add_column("shops", sa.Column("notification_push", sa.Boolean(), nullable=False, server_default="true"))


def downgrade() -> None:
    op.drop_column("shops", "notification_push")
    op.drop_column("shops", "notification_email")
    op.drop_column("shops", "fcm_token")
    op.drop_column("shops", "rating_count")
    op.drop_column("shops", "rating_avg")
    op.drop_column("shops", "total_completed")
    op.drop_column("shops", "total_confirmed")
    op.drop_column("shops", "total_requests")
    op.drop_column("shops", "avg_response_minutes")
    op.drop_column("shops", "opening_hours")
    op.drop_column("shops", "logo_url")
    op.drop_column("shops", "phone")
    op.drop_column("shops", "longitude")
    op.drop_column("shops", "latitude")
    op.drop_column("shops", "zip_code")
    op.drop_column("shops", "city")
    op.drop_column("shops", "description")
