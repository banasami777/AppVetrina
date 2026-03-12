"""create tags and shop tags

Revision ID: 20260312_0002
Revises: 20260312_0001
Create Date: 2026-03-12 13:00:00
"""

from collections.abc import Sequence
import uuid

from alembic import op
import sqlalchemy as sa


revision: str = "20260312_0002"
down_revision: str | None = "20260312_0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


tag_table = sa.table(
    "tags",
    sa.column("id", sa.Uuid()),
    sa.column("slug", sa.String(length=50)),
    sa.column("name_it", sa.String(length=100)),
    sa.column("icon", sa.String(length=50)),
    sa.column("sort_order", sa.Integer()),
)


def upgrade() -> None:
    op.create_table(
        "tags",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=50), nullable=False),
        sa.Column("name_it", sa.String(length=100), nullable=False),
        sa.Column("icon", sa.String(length=50), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tags")),
        sa.UniqueConstraint("slug", name=op.f("uq_tags_slug")),
    )
    op.create_index(op.f("ix_tags_slug"), "tags", ["slug"], unique=True)

    op.create_table(
        "shop_tags",
        sa.Column("shop_id", sa.Uuid(), nullable=False),
        sa.Column("tag_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], name=op.f("fk_shop_tags_shop_id_shops"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], name=op.f("fk_shop_tags_tag_id_tags"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("shop_id", "tag_id", name=op.f("pk_shop_tags")),
    )

    op.bulk_insert(
        tag_table,
        [
            {"id": uuid.uuid4(), "slug": "libreria", "name_it": "Libreria", "icon": "book-open", "sort_order": 10},
            {"id": uuid.uuid4(), "slug": "farmacia", "name_it": "Farmacia / Parafarmacia", "icon": "cross", "sort_order": 20},
            {"id": uuid.uuid4(), "slug": "cancelleria", "name_it": "Cancelleria / Cartoleria", "icon": "pen-tool", "sort_order": 30},
            {"id": uuid.uuid4(), "slug": "ferramenta", "name_it": "Ferramenta", "icon": "hammer", "sort_order": 40},
            {"id": uuid.uuid4(), "slug": "elettronica", "name_it": "Elettronica", "icon": "cpu", "sort_order": 50},
            {"id": uuid.uuid4(), "slug": "animali", "name_it": "Negozio per Animali", "icon": "paw-print", "sort_order": 60},
            {"id": uuid.uuid4(), "slug": "enoteca", "name_it": "Enoteca / Gastronomia", "icon": "wine", "sort_order": 70},
            {"id": uuid.uuid4(), "slug": "abbigliamento", "name_it": "Abbigliamento", "icon": "shirt", "sort_order": 80},
            {"id": uuid.uuid4(), "slug": "casa", "name_it": "Articoli per la Casa", "icon": "home", "sort_order": 90},
            {"id": uuid.uuid4(), "slug": "fiorista", "name_it": "Fiorista", "icon": "flower-2", "sort_order": 100},
            {"id": uuid.uuid4(), "slug": "altro", "name_it": "Altro", "icon": "ellipsis", "sort_order": 110},
        ],
    )


def downgrade() -> None:
    op.drop_table("shop_tags")
    op.drop_index(op.f("ix_tags_slug"), table_name="tags")
    op.drop_table("tags")
