from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tag import Tag


TAG_SEED_DATA: list[dict[str, str | int | None]] = [
    {"slug": "libreria", "name_it": "Libreria", "icon": "book-open", "sort_order": 10},
    {
        "slug": "farmacia",
        "name_it": "Farmacia / Parafarmacia",
        "icon": "cross",
        "sort_order": 20,
    },
    {
        "slug": "cancelleria",
        "name_it": "Cancelleria / Cartoleria",
        "icon": "pen-tool",
        "sort_order": 30,
    },
    {"slug": "ferramenta", "name_it": "Ferramenta", "icon": "hammer", "sort_order": 40},
    {"slug": "elettronica", "name_it": "Elettronica", "icon": "cpu", "sort_order": 50},
    {
        "slug": "animali",
        "name_it": "Negozio per Animali",
        "icon": "paw-print",
        "sort_order": 60,
    },
    {
        "slug": "enoteca",
        "name_it": "Enoteca / Gastronomia",
        "icon": "wine",
        "sort_order": 70,
    },
    {"slug": "abbigliamento", "name_it": "Abbigliamento", "icon": "shirt", "sort_order": 80},
    {"slug": "casa", "name_it": "Articoli per la Casa", "icon": "home", "sort_order": 90},
    {"slug": "fiorista", "name_it": "Fiorista", "icon": "flower-2", "sort_order": 100},
    {"slug": "altro", "name_it": "Altro", "icon": "ellipsis", "sort_order": 110},
]


async def seed_tags(session: AsyncSession) -> Sequence[Tag]:
    result = await session.execute(select(Tag.id).limit(1))
    if result.scalar_one_or_none() is not None:
        existing = await session.execute(select(Tag).order_by(Tag.sort_order.asc(), Tag.name_it.asc()))
        return existing.scalars().all()

    tags = [Tag(**payload) for payload in TAG_SEED_DATA]
    session.add_all(tags)
    await session.flush()
    return tags
