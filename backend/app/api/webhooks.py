import stripe
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.notifications import (
    dispatch_shop_new_request_notification,
    schedule_notification,
)
from app.services.payments import (
    PaymentConfigurationError,
    construct_webhook_event,
    handle_charge_refunded,
    handle_payment_intent_succeeded,
)


router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/stripe", status_code=status.HTTP_200_OK)
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
) -> Response:
    payload = await request.body()
    if stripe_signature is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Stripe signature")

    try:
        event = construct_webhook_event(payload, stripe_signature)
    except PaymentConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Stripe signature") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Stripe payload") from exc

    event_type = event.get("type")
    data_object = event.get("data", {}).get("object", {})

    if event_type == "payment_intent.succeeded":
        transaction = await handle_payment_intent_succeeded(db, data_object)
        await db.commit()
        if transaction is not None:
            schedule_notification(dispatch_shop_new_request_notification(transaction.request_id))
    elif event_type == "charge.refunded":
        await handle_charge_refunded(db, data_object)
        await db.commit()

    return Response(status_code=status.HTTP_200_OK)
