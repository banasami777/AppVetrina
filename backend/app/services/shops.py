import uuid

from sqlalchemy import Select, cast, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import Float

from app.models.shop import Shop
from app.models.tag import ShopTag, Tag
from app.schemas.shop import (
    ShopDetailResponse,
    ShopMeResponse,
    ShopProductPreviewResponse,
    ShopSummaryResponse,
)


async def validate_tag_ids(session: AsyncSession, tag_ids: list[uuid.UUID]) -> list[Tag]:
    if not tag_ids:
        return []

    result = await session.execute(select(Tag).where(Tag.id.in_(tag_ids)))
    tags = list(result.scalars().all())
    found_ids = {tag.id for tag in tags}
    missing = set(tag_ids) - found_ids
    if missing:
        raise ValueError("One or more tags do not exist")
    tags.sort(key=lambda tag: (tag.sort_order, tag.name_it))
    return tags


async def replace_shop_tags(
    session: AsyncSession,
    shop_id: uuid.UUID,
    tag_ids: list[uuid.UUID],
) -> list[Tag]:
    tags = await validate_tag_ids(session, tag_ids)
    await session.execute(delete(ShopTag).where(ShopTag.shop_id == shop_id))
    if tag_ids:
        session.add_all([ShopTag(shop_id=shop_id, tag_id=tag_id) for tag_id in tag_ids])
    await session.flush()
    return tags


async def get_tags_by_shop_ids(
    session: AsyncSession,
    shop_ids: list[uuid.UUID],
) -> dict[uuid.UUID, list[Tag]]:
    if not shop_ids:
        return {}

    result = await session.execute(
        select(ShopTag.shop_id, Tag)
        .join(Tag, Tag.id == ShopTag.tag_id)
        .where(ShopTag.shop_id.in_(shop_ids))
        .order_by(Tag.sort_order.asc(), Tag.name_it.asc())
    )
    mapping: dict[uuid.UUID, list[Tag]] = {shop_id: [] for shop_id in shop_ids}
    for shop_id, tag in result.all():
        mapping.setdefault(shop_id, []).append(tag)
    return mapping


def apply_shop_filters(
    query: Select[tuple[Shop]],
    *,
    search: str | None,
    tag_slug: str | None,
) -> Select[tuple[Shop]]:
    filtered = query.where(Shop.is_active.is_(True))
    if search:
        search_term = f"%{search.strip()}%"
        filtered = filtered.where(
            or_(
                Shop.shop_name.ilike(search_term),
                Shop.description.ilike(search_term),
                Shop.address.ilike(search_term),
                Shop.city.ilike(search_term),
            )
        )
    if tag_slug:
        filtered = filtered.join(ShopTag, ShopTag.shop_id == Shop.id).join(Tag, Tag.id == ShopTag.tag_id)
        filtered = filtered.where(Tag.slug == tag_slug.strip().lower())
    return filtered


def build_distance_expression(lat: float, lng: float):
    earth_radius_m = 6371000.0
    lat1 = func.radians(Shop.latitude)
    lng1 = func.radians(Shop.longitude)
    lat2 = func.radians(lat)
    lng2 = func.radians(lng)
    cosine_distance = (
        func.cos(lat1) * func.cos(lat2) * func.cos(lng2 - lng1)
        + func.sin(lat1) * func.sin(lat2)
    )
    bounded_cosine = func.least(1.0, func.greatest(-1.0, cosine_distance))
    return cast(earth_radius_m * func.acos(bounded_cosine), Float)


def apply_distance_filters(
    query: Select,
    *,
    lat: float | None,
    lng: float | None,
    radius_km: float | None,
) -> tuple[Select, object | None]:
    if lat is None or lng is None:
        return query, None

    distance_expr = build_distance_expression(lat, lng).label("distance_meters")
    filtered = query.where(Shop.latitude.is_not(None), Shop.longitude.is_not(None))
    filtered = filtered.add_columns(distance_expr)
    if radius_km is not None:
        filtered = filtered.where(distance_expr <= radius_km * 1000)
    filtered = filtered.order_by(distance_expr.asc(), Shop.shop_name.asc())
    return filtered, distance_expr


def serialize_shop_summary(
    shop: Shop,
    tags: list[Tag],
    product_count: int = 0,
    distance_meters: float | None = None,
) -> ShopSummaryResponse:
    return ShopSummaryResponse(
        id=shop.id,
        shop_name=shop.shop_name,
        description=shop.description,
        address=shop.address,
        city=shop.city,
        zip_code=shop.zip_code,
        logo_url=shop.logo_url,
        avg_response_minutes=shop.avg_response_minutes,
        rating_avg=shop.rating_avg,
        rating_count=shop.rating_count,
        is_verified=shop.is_verified,
        product_count=product_count,
        distance_meters=distance_meters,
        tags=tags,
    )


def serialize_shop_detail(
    shop: Shop,
    tags: list[Tag],
    *,
    product_count: int = 0,
    latest_products: list[ShopProductPreviewResponse] | None = None,
) -> ShopDetailResponse:
    return ShopDetailResponse(
        **serialize_shop_summary(shop, tags, product_count=product_count).model_dump(),
        latitude=shop.latitude,
        longitude=shop.longitude,
        phone=shop.phone,
        opening_hours=shop.opening_hours,
        total_requests=shop.total_requests,
        total_confirmed=shop.total_confirmed,
        total_completed=shop.total_completed,
        latest_products=latest_products or [],
    )


def serialize_shop_me(shop: Shop, tags: list[Tag]) -> ShopMeResponse:
    return ShopMeResponse(
        **serialize_shop_detail(shop, tags).model_dump(),
        owner_email=shop.owner_email,
        fcm_token=shop.fcm_token,
        notification_email=shop.notification_email,
        notification_push=shop.notification_push,
        is_active=shop.is_active,
    )
