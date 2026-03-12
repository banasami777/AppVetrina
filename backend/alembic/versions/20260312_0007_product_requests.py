"""create product requests

Revision ID: 20260312_0007
Revises: 20260312_0006
Create Date: 2026-03-12 18:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260312_0007"
down_revision: str | None = "20260312_0006"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "product_requests",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("shop_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=True),
        sa.Column("tag_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default="1", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("decline_reason", sa.String(length=300), nullable=True),
        sa.Column("alternative_text", sa.String(length=500), nullable=True),
        sa.Column("pickup_code", sa.String(length=8), nullable=False),
        sa.Column("pickup_deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("picked_up_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_time_minutes", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], name=op.f("fk_product_requests_product_id_products"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], name=op.f("fk_product_requests_shop_id_shops"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name=op.f("fk_product_requests_tag_id_tags"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_product_requests_user_id_users"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], name=op.f("fk_product_requests_variant_id_product_variants"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product_requests")),
    )
    op.create_index(op.f("ix_product_requests_user_id"), "product_requests", ["user_id"], unique=False)
    op.create_index(op.f("ix_product_requests_shop_id"), "product_requests", ["shop_id"], unique=False)
    op.create_index(op.f("ix_product_requests_product_id"), "product_requests", ["product_id"], unique=False)
    op.create_index(op.f("ix_product_requests_variant_id"), "product_requests", ["variant_id"], unique=False)
    op.create_index(op.f("ix_product_requests_tag_id"), "product_requests", ["tag_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_product_requests_tag_id"), table_name="product_requests")
    op.drop_index(op.f("ix_product_requests_variant_id"), table_name="product_requests")
    op.drop_index(op.f("ix_product_requests_product_id"), table_name="product_requests")
    op.drop_index(op.f("ix_product_requests_shop_id"), table_name="product_requests")
    op.drop_index(op.f("ix_product_requests_user_id"), table_name="product_requests")
    op.drop_table("product_requests")
