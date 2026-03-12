import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database import AsyncSessionLocal
from app.models.shop import Shop
from app.services.metrics import update_shop_response_metrics


logger = logging.getLogger(__name__)


async def refresh_shop_metrics(
    session_maker: async_sessionmaker[AsyncSession] | None = None,
) -> int:
    session_factory = session_maker or AsyncSessionLocal

    async with session_factory() as session:
        result = await session.execute(select(Shop.id))
        shop_ids = list(result.scalars().all())

    processed = 0
    for shop_id in shop_ids:
        async with session_factory() as session:
            try:
                await update_shop_response_metrics(session, shop_id)
                await session.commit()
                processed += 1
            except Exception:
                await session.rollback()
                logger.exception("Unhandled error while refreshing metrics for shop %s", shop_id)
    logger.info("Refreshed metrics for %s shops", processed)
    return processed
