from contextlib import asynccontextmanager
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_shop
from app.database import AsyncSessionLocal, get_db
from app.models.shop import Shop
from app.schemas.request import (
    ShopRequestConfirmResponse,
    ShopRequestDeclineRequest,
    ShopRequestPickupRequest,
    ShopRequestPickupResponse,
)
from app.services.metrics import update_shop_response_metrics
from app.services.notifications import (
    dispatch_user_confirmed_notification,
    dispatch_user_declined_notification,
    schedule_notification,
)
from app.services.payments import PaymentConfigurationError, refund_transaction
from app.services.requests import (
    confirm_request,
    decline_request,
    get_shop_request_or_404,
    get_transaction_for_request,
    mark_request_picked_up,
)


router = APIRouter(prefix="/shops/me/requests", tags=["shop-requests"])


@router.post("/{request_id}/confirm", response_model=ShopRequestConfirmResponse)
async def confirm_shop_request(
    request_id: uuid.UUID,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopRequestConfirmResponse:
    try:
        request = await get_shop_request_or_404(db, request_id=request_id, shop_id=current_shop.id)
        request = await confirm_request(db, request=request)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if detail == "Request not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc

    await update_shop_response_metrics(db, current_shop.id)
    await db.commit()
    schedule_notification(dispatch_user_confirmed_notification(request.id))
    return ShopRequestConfirmResponse(
        id=request.id,
        status=request.status,
        pickup_code=request.pickup_code,
        pickup_deadline=request.pickup_deadline,
    )


@router.post("/{request_id}/decline", response_model=ShopRequestConfirmResponse)
async def decline_shop_request(
    request_id: uuid.UUID,
    payload: ShopRequestDeclineRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopRequestConfirmResponse:
    try:
        request = await get_shop_request_or_404(db, request_id=request_id, shop_id=current_shop.id)
        request = await decline_request(
            db,
            request=request,
            reason=payload.reason,
            alternative_text=payload.alternative_text,
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if detail == "Request not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc

    await update_shop_response_metrics(db, current_shop.id)
    transaction = await get_transaction_for_request(db, request.id)
    await db.commit()

    if transaction is not None:
        async def _refund_and_notify():
            async with get_db_session() as session:
                tx = await get_transaction_for_request(session, request.id)
                if tx is not None:
                    try:
                        await refund_transaction(session, tx)
                        await session.commit()
                    except PaymentConfigurationError:
                        await session.rollback()
                await dispatch_user_declined_notification(request.id)

        schedule_notification(_refund_and_notify())
    else:
        schedule_notification(dispatch_user_declined_notification(request.id))

    return ShopRequestConfirmResponse(
        id=request.id,
        status=request.status,
        pickup_code=request.pickup_code,
        pickup_deadline=request.pickup_deadline,
    )


@router.post("/{request_id}/pickup", response_model=ShopRequestPickupResponse)
async def pickup_shop_request(
    request_id: uuid.UUID,
    payload: ShopRequestPickupRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopRequestPickupResponse:
    try:
        request = await get_shop_request_or_404(db, request_id=request_id, shop_id=current_shop.id)
        request = await mark_request_picked_up(db, request=request, pickup_code=payload.pickup_code)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if detail == "Request not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc

    transaction = await get_transaction_for_request(db, request.id)
    await db.commit()

    if transaction is not None:
        async def _refund_pickup_deposit():
            async with get_db_session() as session:
                tx = await get_transaction_for_request(session, request.id)
                if tx is None:
                    return
                try:
                    await refund_transaction(session, tx)
                    await session.commit()
                except PaymentConfigurationError:
                    await session.rollback()

        schedule_notification(_refund_pickup_deposit())

    return ShopRequestPickupResponse(
        id=request.id,
        status=request.status,
        pickup_code=request.pickup_code,
        picked_up_at=request.picked_up_at,
    )


@asynccontextmanager
async def get_db_session():
    async with AsyncSessionLocal() as session:
        yield session
