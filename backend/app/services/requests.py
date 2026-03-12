import random
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.product import Product, ProductImage, ProductVariant
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.request import (
    RequestDetailResponse,
    RequestProductResponse,
    RequestShopResponse,
    RequestSummaryResponse,
    RequestVariantResponse,
)
from app.schemas.transaction import TransactionCreateResponse


settings = get_settings()

ACTIVE_REQUEST_STATUSES = {"pending", "confirmed"}
HISTORY_REQUEST_STATUSES = {"picked_up", "declined", "expired", "cancelled", "no_show"}


def utcnow() -> datetime:
    return datetime.now(UTC)


def sanitize_notes(notes: str | None) -> str | None:
    if notes is None:
        return None
    without_html = re.sub(r"<[^>]+>", "", notes)
    normalized = without_html.strip()
    return normalized or None


def generate_pickup_code() -> str:
    return f"{random.randint(0, 999999):06d}"


def request_load_options():
    return (
        selectinload(ProductRequest.product).selectinload(Product.images),
        selectinload(ProductRequest.shop),
        selectinload(ProductRequest.variant),
        selectinload(ProductRequest.review),
    )


async def get_request_with_relations(
    db: AsyncSession,
    request_id: uuid.UUID,
) -> ProductRequest | None:
    result = await db.execute(
        select(ProductRequest)
        .options(*request_load_options())
        .where(ProductRequest.id == request_id)
    )
    return result.scalar_one_or_none()


async def get_product_for_request(
    db: AsyncSession,
    product_id: uuid.UUID,
) -> Product | None:
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.shop))
        .where(Product.id == product_id)
    )
    return result.scalar_one_or_none()


async def validate_request_payload(
    db: AsyncSession,
    *,
    user: User,
    product_id: uuid.UUID,
    variant_id: uuid.UUID | None,
) -> tuple[Product, ProductVariant | None]:
    product = await get_product_for_request(db, product_id)
    if product is None or not product.is_active or not product.is_available:
        raise ValueError("Product not available")

    variant = None
    if variant_id is not None:
        variant = next((item for item in product.variants if item.id == variant_id), None)
        if variant is None:
            raise ValueError("Variant does not belong to product")
        if not variant.is_available:
            raise ValueError("Variant not available")

    result = await db.execute(
        select(func.count(ProductRequest.id)).where(
            ProductRequest.user_id == user.id,
            ProductRequest.status.in_(ACTIVE_REQUEST_STATUSES),
        )
    )
    active_count = int(result.scalar_one())
    if active_count >= settings.max_active_requests_per_user:
        raise ValueError("Maximum number of active requests reached")

    return product, variant


def serialize_request_summary(request: ProductRequest) -> RequestSummaryResponse:
    cover_image = request.product.images[0].image_url if request.product.images else None
    variant = request.variant
    return RequestSummaryResponse(
        id=request.id,
        status=request.status,
        quantity=request.quantity,
        notes=request.notes,
        has_review=request.review is not None,
        pickup_code=request.pickup_code,
        response_deadline=request.response_deadline,
        pickup_deadline=request.pickup_deadline,
        created_at=request.created_at,
        product=RequestProductResponse(
            id=request.product.id,
            name=request.product.name,
            image_url=cover_image,
            price_cents=request.product.price_cents,
        ),
        shop=RequestShopResponse(
            id=request.shop.id,
            shop_name=request.shop.shop_name,
            address=request.shop.address,
            city=request.shop.city,
            phone=request.shop.phone,
        ),
        variant=(
            RequestVariantResponse(
                id=variant.id,
                label=variant.label,
                variant_type=variant.variant_type,
                price_cents_override=variant.price_cents_override,
            )
            if variant is not None
            else None
        ),
    )


def serialize_request_detail(
    request: ProductRequest,
    transaction: TransactionCreateResponse | None = None,
) -> RequestDetailResponse:
    return RequestDetailResponse(
        **serialize_request_summary(request).model_dump(),
        decline_reason=request.decline_reason,
        alternative_text=request.alternative_text,
        responded_at=request.responded_at,
        picked_up_at=request.picked_up_at,
        response_time_minutes=request.response_time_minutes,
        transaction=transaction,
    )


async def create_product_request(
    db: AsyncSession,
    *,
    user: User,
    product: Product,
    variant: ProductVariant | None,
    quantity: int,
    notes: str | None,
) -> ProductRequest:
    request = ProductRequest(
        user_id=user.id,
        shop_id=product.shop_id,
        product_id=product.id,
        variant_id=variant.id if variant is not None else None,
        tag_id=product.tag_id,
        quantity=quantity,
        notes=sanitize_notes(notes),
        status="pending",
        pickup_code=generate_pickup_code(),
        response_deadline=utcnow() + timedelta(minutes=settings.request_response_timeout_minutes),
    )
    db.add(request)
    await db.flush()
    await db.execute(
        update(Product)
        .where(Product.id == product.id)
        .values(booking_count=Product.booking_count + 1)
    )
    await db.execute(
        update(Shop)
        .where(Shop.id == product.shop_id)
        .values(total_requests=Shop.total_requests + 1)
    )
    await db.flush()
    loaded = await get_request_with_relations(db, request.id)
    assert loaded is not None
    return loaded


def apply_request_filters(
    query: Select,
    *,
    status: str | None,
) -> Select:
    filtered = query
    if status:
        filtered = filtered.where(ProductRequest.status == status)
    return filtered


async def list_user_requests(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    status: str | None,
    statuses: set[str] | None,
    limit: int,
    offset: int,
) -> tuple[list[ProductRequest], int]:
    query = (
        select(ProductRequest)
        .options(*request_load_options())
        .where(ProductRequest.user_id == user_id)
    )
    if statuses is not None:
        query = query.where(ProductRequest.status.in_(statuses))
    query = apply_request_filters(query, status=status)
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        query.order_by(ProductRequest.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().unique().all()), total


async def list_shop_requests(
    db: AsyncSession,
    *,
    shop_id: uuid.UUID,
    limit: int,
    offset: int,
) -> tuple[list[ProductRequest], int]:
    priority = case_for_pending_first()
    query = (
        select(ProductRequest)
        .options(*request_load_options())
        .where(ProductRequest.shop_id == shop_id)
    )
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        query.order_by(priority.asc(), ProductRequest.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().unique().all()), total


def case_for_pending_first():
    return case((ProductRequest.status == "pending", 0), else_=1)


async def get_shop_request_or_404(
    db: AsyncSession,
    *,
    request_id: uuid.UUID,
    shop_id: uuid.UUID,
) -> ProductRequest:
    request = await get_request_with_relations(db, request_id)
    if request is None or request.shop_id != shop_id:
        raise ValueError("Request not found")
    return request


def validate_shop_can_respond(request: ProductRequest) -> None:
    if request.status != "pending":
        raise ValueError("Request is not pending")
    if request.response_deadline <= utcnow():
        raise ValueError("Request has expired")


def compute_response_minutes(request: ProductRequest) -> float:
    delta = utcnow() - request.created_at
    return round(delta.total_seconds() / 60, 2)


async def confirm_request(
    db: AsyncSession,
    *,
    request: ProductRequest,
) -> ProductRequest:
    validate_shop_can_respond(request)
    request.status = "confirmed"
    request.responded_at = utcnow()
    request.response_time_minutes = compute_response_minutes(request)
    request.pickup_deadline = request.responded_at + timedelta(hours=settings.pickup_deadline_hours)
    await db.flush()
    return request


async def decline_request(
    db: AsyncSession,
    *,
    request: ProductRequest,
    reason: str | None,
    alternative_text: str | None,
) -> ProductRequest:
    validate_shop_can_respond(request)
    request.status = "declined"
    request.decline_reason = reason.strip() if reason else None
    request.alternative_text = alternative_text.strip() if alternative_text else None
    request.responded_at = utcnow()
    request.response_time_minutes = compute_response_minutes(request)
    await db.flush()
    return request


async def get_transaction_for_request(
    db: AsyncSession,
    request_id: uuid.UUID,
) -> Transaction | None:
    result = await db.execute(
        select(Transaction).where(Transaction.request_id == request_id)
    )
    return result.scalar_one_or_none()


async def mark_request_picked_up(
    db: AsyncSession,
    *,
    request: ProductRequest,
    pickup_code: str,
) -> ProductRequest:
    if request.status != "confirmed":
        raise ValueError("Request is not confirmed")
    if request.pickup_code.strip().lower() != pickup_code.strip().lower():
        raise ValueError("Invalid pickup code")
    request.status = "picked_up"
    request.picked_up_at = utcnow()
    await db.execute(
        update(Shop)
        .where(Shop.id == request.shop_id)
        .values(total_completed=Shop.total_completed + 1)
    )
    await db.flush()
    return request
