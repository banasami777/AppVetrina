from datetime import UTC, datetime
import uuid

import stripe
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionCreateResponse


settings = get_settings()
stripe.api_key = settings.stripe_secret_key


class PaymentConfigurationError(RuntimeError):
    pass


def ensure_stripe_configured() -> None:
    if not settings.stripe_secret_key:
        raise PaymentConfigurationError("Stripe is not configured")


async def get_or_create_stripe_customer(db: AsyncSession, user: User) -> str:
    ensure_stripe_configured()
    if user.stripe_customer_id:
        return user.stripe_customer_id

    customer = stripe.Customer.create(
        email=user.email,
        name=user.full_name,
        metadata={"user_id": str(user.id)},
    )
    user.stripe_customer_id = customer["id"]
    await db.flush()
    return user.stripe_customer_id


async def create_request_payment(
    db: AsyncSession,
    *,
    user: User,
    request_id: uuid.UUID,
) -> TransactionCreateResponse:
    customer_id = await get_or_create_stripe_customer(db, user)
    payment_intent = stripe.PaymentIntent.create(
        amount=settings.deposit_amount_cents,
        currency="eur",
        customer=customer_id,
        automatic_payment_methods={"enabled": True},
        capture_method="automatic",
        metadata={"request_id": str(request_id), "user_id": str(user.id)},
    )
    transaction = Transaction(
        request_id=request_id,
        user_id=user.id,
        amount_cents=settings.deposit_amount_cents,
        currency="eur",
        stripe_payment_intent_id=payment_intent["id"],
        status="pending",
    )
    db.add(transaction)
    await db.flush()
    return TransactionCreateResponse(
        id=transaction.id,
        amount_cents=transaction.amount_cents,
        stripe_client_secret=payment_intent["client_secret"],
    )


def construct_webhook_event(payload: bytes, signature: str):
    ensure_stripe_configured()
    if not settings.stripe_webhook_secret:
        raise PaymentConfigurationError("Stripe webhook secret is not configured")
    return stripe.Webhook.construct_event(
        payload=payload,
        sig_header=signature,
        secret=settings.stripe_webhook_secret,
    )


async def handle_payment_intent_succeeded(
    db: AsyncSession,
    payment_intent: dict,
) -> Transaction | None:
    result = await db.execute(
        select(Transaction).where(
            Transaction.stripe_payment_intent_id == payment_intent["id"]
        )
    )
    transaction = result.scalar_one_or_none()
    if transaction is None:
        return None
    transaction.status = "captured"
    latest_charge = payment_intent.get("latest_charge")
    if isinstance(latest_charge, str):
        transaction.stripe_charge_id = latest_charge
    elif isinstance(latest_charge, dict):
        transaction.stripe_charge_id = latest_charge.get("id")
    await db.flush()
    return transaction


async def handle_charge_refunded(
    db: AsyncSession,
    charge: dict,
) -> Transaction | None:
    charge_id = charge.get("id")
    if not charge_id:
        return None
    result = await db.execute(
        select(Transaction).where(Transaction.stripe_charge_id == charge_id)
    )
    transaction = result.scalar_one_or_none()
    if transaction is None:
        return None
    transaction.status = "refunded"
    transaction.refunded_at = datetime.now(UTC)
    await db.flush()
    return transaction


async def refund_transaction(db: AsyncSession, transaction: Transaction) -> Transaction:
    ensure_stripe_configured()
    if transaction.stripe_payment_intent_id and transaction.status == "captured":
        stripe.Refund.create(payment_intent=transaction.stripe_payment_intent_id)
        transaction.status = "refunded"
        transaction.refunded_at = datetime.now(UTC)
        await db.flush()
    return transaction


async def list_user_transactions(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    limit: int,
    offset: int,
) -> tuple[list[Transaction], int]:
    query = select(Transaction).where(Transaction.user_id == user_id)
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        query.order_by(Transaction.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().all()), total
