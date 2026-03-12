import logging
import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database import AsyncSessionLocal
from app.models.request import ProductRequest
from app.services.notifications import dispatch_user_pickup_reminder_notification
from app.services.requests import utcnow


logger = logging.getLogger(__name__)
REMINDER_WINDOW_HOURS = 6


async def send_pickup_reminders(
    session_maker: async_sessionmaker[AsyncSession] | None = None,
) -> int:
    session_factory = session_maker or AsyncSessionLocal
    now = utcnow()
    reminder_deadline = now + timedelta(hours=REMINDER_WINDOW_HOURS)

    async with session_factory() as session:
        result = await session.execute(
            select(ProductRequest.id).where(
                ProductRequest.status == "confirmed",
                ProductRequest.pickup_deadline.is_not(None),
                ProductRequest.pickup_deadline >= now,
                ProductRequest.pickup_deadline <= reminder_deadline,
                ProductRequest.reminder_sent.is_(False),
            )
        )
        request_ids = list(result.scalars().all())

    processed = 0
    for request_id in request_ids:
        if await _send_single_reminder(session_factory, request_id):
            processed += 1
    logger.info("Sent %s pickup reminders", processed)
    return processed


async def _send_single_reminder(
    session_factory: async_sessionmaker[AsyncSession],
    request_id: uuid.UUID,
) -> bool:
    async with session_factory() as session:
        try:
            request = await session.get(ProductRequest, request_id)
            now = utcnow()
            if (
                request is None
                or request.status != "confirmed"
                or request.pickup_deadline is None
                or request.pickup_deadline < now
                or request.pickup_deadline > now + timedelta(hours=REMINDER_WINDOW_HOURS)
                or request.reminder_sent
            ):
                return False

            request.reminder_sent = True
            await session.commit()
            await dispatch_user_pickup_reminder_notification(request.id)
            logger.info("Sent pickup reminder for request %s", request.id)
            return True
        except Exception:
            await session.rollback()
            logger.exception("Unhandled error while sending reminder for request %s", request_id)
            return False
