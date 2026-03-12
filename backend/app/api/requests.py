import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_shop,
    get_current_shop_from_token,
    get_current_user,
    get_current_user_from_token,
)
from app.database import get_db
from app.models.shop import Shop
from app.models.user import User
from app.schemas.request import (
    RequestCreateRequest,
    RequestDetailResponse,
    RequestListResponse,
    REQUEST_STATUSES,
)
from app.services.requests import (
    ACTIVE_REQUEST_STATUSES,
    HISTORY_REQUEST_STATUSES,
    create_product_request,
    get_product_for_request,
    get_request_with_relations,
    list_shop_requests,
    list_user_requests,
    serialize_request_detail,
    serialize_request_summary,
    utcnow,
    validate_request_payload,
)
from app.services.payments import PaymentConfigurationError, create_request_payment


router = APIRouter(tags=["requests"])
optional_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    authorization: HTTPAuthorizationCredentials | None = Depends(optional_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if authorization is None:
        return None
    try:
        return await get_current_user_from_token(authorization.credentials, db)
    except HTTPException:
        return None


async def get_current_shop_optional(
    authorization: HTTPAuthorizationCredentials | None = Depends(optional_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Shop | None:
    if authorization is None:
        return None
    try:
        return await get_current_shop_from_token(authorization.credentials, db)
    except HTTPException:
        return None


@router.post("/requests", response_model=RequestDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: RequestCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequestDetailResponse:
    try:
        product, variant = await validate_request_payload(
            db,
            user=current_user,
            product_id=payload.product_id,
            variant_id=payload.variant_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    request = await create_product_request(
        db,
        user=current_user,
        product=product,
        variant=variant,
        quantity=payload.quantity,
        notes=payload.notes,
    )
    try:
        transaction = await create_request_payment(
            db,
            user=current_user,
            request_id=request.id,
        )
    except PaymentConfigurationError as exc:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    await db.commit()
    return serialize_request_detail(request, transaction=transaction)


@router.get("/requests", response_model=RequestListResponse)
async def list_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequestListResponse:
    if status_filter is not None and status_filter not in REQUEST_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid request status")

    requests, total = await list_user_requests(
        db,
        user_id=current_user.id,
        status=status_filter,
        statuses=None,
        limit=limit,
        offset=offset,
    )
    return RequestListResponse(
        items=[serialize_request_summary(item) for item in requests],
        total=total,
    )


@router.get("/requests/{request_id}", response_model=RequestDetailResponse)
async def get_request_detail(
    request_id: uuid.UUID,
    current_user: User | None = Depends(get_current_user_optional),
    current_shop: Shop | None = Depends(get_current_shop_optional),
    db: AsyncSession = Depends(get_db),
) -> RequestDetailResponse:
    request = await get_request_with_relations(db, request_id)
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if current_user is not None and request.user_id == current_user.id:
        return serialize_request_detail(request)
    if current_shop is not None and request.shop_id == current_shop.id:
        return serialize_request_detail(request)
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to access this request")


@router.post("/requests/{request_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_request(
    request_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    request = await get_request_with_relations(db, request_id)
    if request is None or request.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if request.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending requests can be cancelled")

    request.status = "cancelled"
    request.responded_at = utcnow()
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/shops/me/requests", response_model=RequestListResponse)
async def list_my_shop_requests(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> RequestListResponse:
    requests, total = await list_shop_requests(
        db,
        shop_id=current_shop.id,
        limit=limit,
        offset=offset,
    )
    return RequestListResponse(
        items=[serialize_request_summary(item) for item in requests],
        total=total,
    )


@router.get("/users/me/orders/active", response_model=RequestListResponse)
async def list_active_orders(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequestListResponse:
    requests, total = await list_user_requests(
        db,
        user_id=current_user.id,
        status=None,
        statuses=ACTIVE_REQUEST_STATUSES,
        limit=limit,
        offset=offset,
    )
    return RequestListResponse(
        items=[serialize_request_summary(item) for item in requests],
        total=total,
    )


@router.get("/users/me/orders/history", response_model=RequestListResponse)
async def list_order_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequestListResponse:
    requests, total = await list_user_requests(
        db,
        user_id=current_user.id,
        status=None,
        statuses=HISTORY_REQUEST_STATUSES,
        limit=limit,
        offset=offset,
    )
    return RequestListResponse(
        items=[serialize_request_summary(item) for item in requests],
        total=total,
    )
