"""add stripe transactions

Revision ID: 20260312_0008
Revises: 20260312_0007
Create Date: 2026-03-12 19:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260312_0008"
down_revision: str | None = "20260312_0007"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("stripe_customer_id", sa.String(length=100), nullable=True))

    op.create_table(
        "transactions",
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="eur", nullable=False),
        sa.Column("stripe_payment_intent_id", sa.String(length=100), nullable=False),
        sa.Column("stripe_charge_id", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("refunded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["product_requests.id"], name=op.f("fk_transactions_request_id_product_requests"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_transactions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transactions")),
        sa.UniqueConstraint("request_id", name=op.f("uq_transactions_request_id")),
    )
    op.create_index(op.f("ix_transactions_request_id"), "transactions", ["request_id"], unique=True)
    op.create_index(op.f("ix_transactions_user_id"), "transactions", ["user_id"], unique=False)
    op.create_index(op.f("ix_transactions_stripe_payment_intent_id"), "transactions", ["stripe_payment_intent_id"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_transactions_stripe_payment_intent_id"), table_name="transactions")
    op.drop_index(op.f("ix_transactions_user_id"), table_name="transactions")
    op.drop_index(op.f("ix_transactions_request_id"), table_name="transactions")
    op.drop_table("transactions")
    op.drop_column("users", "stripe_customer_id")
