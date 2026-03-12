import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database import AsyncSessionLocal
from app.models.request import ProductRequest
from app.services.notifications import dispatch_user_expired_notification
from app.services.payments import PaymentConfigurationError, refund_transaction
from app.services.requests import get_transaction_for_request, utcnow


logger = logging.getLogger(__name__)


async def expire_pending_requests(
    session_maker: async_sessionmaker[AsyncSession] | None = None,
) -> int:
    session_factory = session_maker or AsyncSessionLocal

    async with session_factory() as session:
        result = await session.execute(
            select(ProductRequest.id).where(
                ProductRequest.status == "pending",
                ProductRequest.response_deadline < utcnow(),
            )
        )
        request_ids = list(result.scalars().all())

    processed = 0
    for request_id in request_ids:
        if await _expire_single_request(session_factory, request_id):
            processed += 1
    logger.info("Expired %s pending requests", processed)
    return processed


async def _expire_single_request(
    session_factory: async_sessionmaker[AsyncSession],
    request_id: uuid.UUID,
) -> bool:
    async with session_factory() as session:
        try:
            request = await session.get(ProductRequest, request_id)
            if request is None or request.status != "pending" or request.response_deadline >= utcnow():
                return False

            request.status = "expired"
            if request.responded_at is None:
                request.responded_at = utcnow()

            transaction = await get_transaction_for_request(session, request.id)
            if transaction is not None:
                try:
                    await refund_transaction(session, transaction)
                except PaymentConfigurationError:
                    logger.exception("Refund failed while expiring request %s", request.id)
                    await session.rollback()
                    return False

            await session.commit()
            await dispatch_user_expired_notification(request.id)
            logger.info("Expired request %s", request.id)
            return True
        except Exception:
            await session.rollback()
            logger.exception("Unhandled error while expiring request %s", request_id)
            return False
