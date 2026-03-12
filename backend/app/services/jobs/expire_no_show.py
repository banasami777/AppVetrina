import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database import AsyncSessionLocal
from app.models.request import ProductRequest
from app.services.requests import utcnow


logger = logging.getLogger(__name__)


async def expire_no_show_requests(
    session_maker: async_sessionmaker[AsyncSession] | None = None,
) -> int:
    session_factory = session_maker or AsyncSessionLocal

    async with session_factory() as session:
        result = await session.execute(
            select(ProductRequest.id).where(
                ProductRequest.status == "confirmed",
                ProductRequest.pickup_deadline.is_not(None),
                ProductRequest.pickup_deadline < utcnow(),
            )
        )
        request_ids = list(result.scalars().all())

    processed = 0
    for request_id in request_ids:
        if await _expire_single_no_show(session_factory, request_id):
            processed += 1
    logger.info("Marked %s requests as no_show", processed)
    return processed


async def _expire_single_no_show(
    session_factory: async_sessionmaker[AsyncSession],
    request_id: uuid.UUID,
) -> bool:
    async with session_factory() as session:
        try:
            request = await session.get(ProductRequest, request_id)
            if (
                request is None
                or request.status != "confirmed"
                or request.pickup_deadline is None
                or request.pickup_deadline >= utcnow()
            ):
                return False

            request.status = "no_show"
            await session.commit()
            logger.info("Marked request %s as no_show", request.id)
            return True
        except Exception:
            await session.rollback()
            logger.exception("Unhandled error while processing no_show request %s", request_id)
            return False
