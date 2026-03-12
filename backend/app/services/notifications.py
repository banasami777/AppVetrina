import asyncio
import logging
from functools import lru_cache
from pathlib import Path

import resend
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models.product import Product
from app.models.review import Review
from app.models.request import ProductRequest


logger = logging.getLogger(__name__)
settings = get_settings()

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


@lru_cache
def _load_template(name: str) -> str:
    return (TEMPLATES_DIR / name).read_text(encoding="utf-8")


def _price_label(price_cents: int) -> str:
    return f"EUR {(price_cents / 100):.2f}"


def _build_request_context(request: ProductRequest) -> dict[str, str]:
    image_url = request.product.images[0].image_url if request.product.images else "-"
    return {
        "user_name": request.user.full_name,
        "product_name": request.product.name,
        "price_label": _price_label(request.product.price_cents),
        "quantity": str(request.quantity),
        "variant_label": request.variant.label if request.variant is not None else "Nessuna",
        "notes": request.notes or "Nessuna nota",
        "image_url": image_url,
        "action_url": f"{settings.frontend_url}/shop/requests",
        "shop_name": request.shop.shop_name,
        "pickup_code": request.pickup_code,
        "pickup_deadline": request.pickup_deadline.isoformat() if request.pickup_deadline else "Da definire",
        "decline_reason": request.decline_reason or "Non specificato",
        "alternative_text": request.alternative_text or "Nessuna alternativa",
    }


async def send_email(*, to: str, subject: str, html: str) -> bool:
    if not settings.resend_api_key or not settings.from_email:
        logger.info("Skipping email send because Resend is not configured")
        return False

    resend.api_key = settings.resend_api_key

    def _send() -> None:
        resend.Emails.send(
            {
                "from": settings.from_email,
                "to": to,
                "subject": subject,
                "html": html,
            }
        )

    try:
        await asyncio.to_thread(_send)
        return True
    except Exception:
        logger.exception("Email delivery failed")
        return False


async def _load_request_for_notifications(
    db: AsyncSession,
    request_id,
) -> ProductRequest | None:
    result = await db.execute(
        select(ProductRequest)
        .options(
            selectinload(ProductRequest.user),
            selectinload(ProductRequest.shop),
            selectinload(ProductRequest.product).selectinload(Product.images),
            selectinload(ProductRequest.variant),
        )
        .where(ProductRequest.id == request_id)
    )
    return result.scalar_one_or_none()


async def notify_shop_new_request(db: AsyncSession, request_id) -> bool:
    request = await _load_request_for_notifications(db, request_id)
    if request is None or not request.shop.notification_email:
        return False
    html = _load_template("new_request.html").format(**_build_request_context(request))
    return await send_email(
        to=request.shop.owner_email,
        subject=f"Nuova richiesta: {request.product.name}",
        html=html,
    )


async def notify_user_confirmed(db: AsyncSession, request_id) -> bool:
    request = await _load_request_for_notifications(db, request_id)
    if request is None:
        return False
    html = _load_template("request_confirmed.html").format(**_build_request_context(request))
    return await send_email(
        to=request.user.email,
        subject=f"Richiesta confermata: {request.product.name}",
        html=html,
    )


async def notify_user_declined(db: AsyncSession, request_id) -> bool:
    request = await _load_request_for_notifications(db, request_id)
    if request is None:
        return False
    html = _load_template("request_declined.html").format(**_build_request_context(request))
    return await send_email(
        to=request.user.email,
        subject=f"Richiesta non confermata: {request.product.name}",
        html=html,
    )


async def notify_user_expired(db: AsyncSession, request_id) -> bool:
    request = await _load_request_for_notifications(db, request_id)
    if request is None:
        return False
    html = _load_template("request_expired.html").format(**_build_request_context(request))
    return await send_email(
        to=request.user.email,
        subject=f"Richiesta scaduta: {request.product.name}",
        html=html,
    )


async def notify_user_pickup_reminder(db: AsyncSession, request_id) -> bool:
    request = await _load_request_for_notifications(db, request_id)
    if request is None:
        return False
    html = _load_template("pickup_reminder.html").format(**_build_request_context(request))
    return await send_email(
        to=request.user.email,
        subject=f"Promemoria ritiro: {request.product.name}",
        html=html,
    )


async def notify_shop_new_review(db: AsyncSession, review_id) -> bool:
    result = await db.execute(
        select(Review)
        .options(
            selectinload(Review.user),
            selectinload(Review.shop),
            selectinload(Review.request).selectinload(ProductRequest.product),
        )
        .where(Review.id == review_id)
    )
    review = result.scalar_one_or_none()
    if review is None or not review.shop.notification_email:
        return False
    stars = "★" * review.rating + "☆" * (5 - review.rating)
    html = (
        "<div style='font-family:Arial,sans-serif;line-height:1.5;color:#111827;'>"
        f"<h2 style='margin:0 0 12px 0;'>Nuova recensione per {review.shop.shop_name}</h2>"
        f"<p style='margin:0 0 8px 0;'><strong>Cliente:</strong> {review.user.full_name}</p>"
        f"<p style='margin:0 0 8px 0;'><strong>Prodotto:</strong> {review.request.product.name}</p>"
        f"<p style='margin:0 0 8px 0;'><strong>Valutazione:</strong> {stars} ({review.rating}/5)</p>"
        f"<p style='margin:0;'><strong>Commento:</strong> {review.comment or 'Nessun commento'}</p>"
        "</div>"
    )
    return await send_email(
        to=review.shop.owner_email,
        subject=f"Nuova recensione: {review.rating}/5",
        html=html,
    )


async def send_push_notification_stub(*_args, **_kwargs) -> bool:
    logger.info("Push notification stub invoked")
    return False


async def dispatch_shop_new_request_notification(request_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_shop_new_request(session, request_id)


async def dispatch_user_confirmed_notification(request_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_user_confirmed(session, request_id)


async def dispatch_user_declined_notification(request_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_user_declined(session, request_id)


async def dispatch_user_expired_notification(request_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_user_expired(session, request_id)


async def dispatch_user_pickup_reminder_notification(request_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_user_pickup_reminder(session, request_id)


async def dispatch_shop_new_review_notification(review_id) -> bool:
    async with AsyncSessionLocal() as session:
        return await notify_shop_new_review(session, review_id)


def schedule_notification(coroutine) -> None:
    try:
        loop = asyncio.get_running_loop()
        task = loop.create_task(coroutine)

        def _log_task_result(completed_task: asyncio.Task) -> None:
            try:
                completed_task.result()
            except Exception:
                logger.exception("Scheduled notification failed")

        task.add_done_callback(_log_task_result)
    except RuntimeError:
        logger.warning("No running loop available, notification not scheduled")
