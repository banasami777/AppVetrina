import asyncio
import uuid
from collections import Counter

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.product import Product
from app.models.shop import Shop
from app.models.tag import Tag
from app.models.user import User
from app.schemas.feed import (
    FeedProductListResponse,
    FeedProductImageResponse,
    FeedProductItemResponse,
    FeedProductShopResponse,
    FeedSectionResponse,
    FeedShopItemResponse,
    HomeFeedResponse,
)
from app.services.products import (
    apply_product_distance,
    apply_product_public_filters,
    apply_product_sorting,
    count_active_products_by_shop_ids,
)
from app.services.shops import build_distance_expression


settings = get_settings()


def _distance_km(distance_meters: float | None) -> float | None:
    if distance_meters is None:
        return None
    return round(distance_meters / 1000, 2)


async def resolve_user_location(
    *,
    user: User,
    lat: float | None,
    lng: float | None,
) -> tuple[float, float]:
    resolved_lat = lat if lat is not None else user.latitude
    resolved_lng = lng if lng is not None else user.longitude
    if resolved_lat is None or resolved_lng is None:
        raise ValueError("User location is required")
    return resolved_lat, resolved_lng


def _product_query_base() -> Select:
    return select(Product).options(
        selectinload(Product.images),
        selectinload(Product.shop),
        selectinload(Product.tag),
    )


async def _load_products(
    db: AsyncSession,
    *,
    lat: float,
    lng: float,
    radius_km: float,
    limit: int,
    tag_slug: str | None = None,
    order_mode: str = "distance",
) -> list[tuple[Product, float | None]]:
    query = apply_product_public_filters(
        _product_query_base(),
        tag_slug=tag_slug,
        search=None,
        price_min=None,
        price_max=None,
        brand=None,
        is_handmade=None,
    )
    query, distance_expr = apply_product_distance(
        query,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
    )
    query = apply_product_sorting(
        query,
        sort_by="popular" if order_mode == "popular" else "distance",
        distance_expr=distance_expr,
    ).limit(limit)
    rows = (await db.execute(query)).unique().all()
    items: list[tuple[Product, float | None]] = []
    for row in rows:
        if distance_expr is None:
            items.append((row[0], None))
        else:
            product, distance = row
            items.append((product, distance))
    return items


def serialize_feed_product(
    product: Product,
    *,
    distance_meters: float | None,
) -> FeedProductItemResponse:
    images = []
    if product.images:
        images.append(FeedProductImageResponse(image_url=product.images[0].image_url))
    return FeedProductItemResponse(
        id=product.id,
        name=product.name,
        price_cents=product.price_cents,
        images=images,
        shop=FeedProductShopResponse(
            id=product.shop.id,
            shop_name=product.shop.shop_name,
            distance_km=_distance_km(distance_meters),
        ),
        tag=product.tag,
    )


async def get_personalized_products(
    db: AsyncSession,
    *,
    user: User,
    lat: float,
    lng: float,
) -> list[FeedProductItemResponse]:
    # Real user preference history arrives with the requests module.
    products = await _load_products(
        db,
        lat=lat,
        lng=lng,
        radius_km=settings.feed_radius_km,
        limit=settings.feed_max_items_per_section,
        order_mode="popular",
    )
    return [
        serialize_feed_product(product, distance_meters=distance)
        for product, distance in products
    ]


async def get_nearby_products(
    db: AsyncSession,
    *,
    lat: float,
    lng: float,
) -> list[FeedProductItemResponse]:
    products = await _load_products(
        db,
        lat=lat,
        lng=lng,
        radius_km=settings.feed_radius_km,
        limit=settings.feed_max_items_per_section,
        order_mode="distance",
    )
    return [
        serialize_feed_product(product, distance_meters=distance)
        for product, distance in products
    ]


async def get_category_sections(
    db: AsyncSession,
    *,
    lat: float,
    lng: float,
) -> list[FeedSectionResponse]:
    candidate_rows = await _load_products(
        db,
        lat=lat,
        lng=lng,
        radius_km=settings.feed_radius_km,
        limit=max(settings.feed_max_items_per_section * settings.feed_max_tag_sections, 12),
        order_mode="popular",
    )
    if not candidate_rows:
        return []

    tag_counter = Counter(product.tag.slug for product, _ in candidate_rows)
    top_tag_slugs = [
        slug for slug, _count in tag_counter.most_common(settings.feed_max_tag_sections)
    ]
    sections: list[FeedSectionResponse] = []
    for slug in top_tag_slugs:
        tag_rows = await _load_products(
            db,
            lat=lat,
            lng=lng,
            radius_km=settings.feed_radius_km,
            limit=settings.feed_max_items_per_section,
            tag_slug=slug,
            order_mode="popular",
        )
        if not tag_rows:
            continue
        tag = tag_rows[0][0].tag
        sections.append(
            FeedSectionResponse(
                tag_slug=tag.slug,
                tag_name=tag.name_it,
                products=[
                    serialize_feed_product(product, distance_meters=distance)
                    for product, distance in tag_rows
                ],
            )
        )
    return sections


async def get_featured_shops(
    db: AsyncSession,
    *,
    lat: float,
    lng: float,
) -> list[FeedShopItemResponse]:
    distance_expr = build_distance_expression(lat, lng).label("distance_meters")
    query = (
        select(Shop, distance_expr)
        .where(
            Shop.is_active.is_(True),
            Shop.latitude.is_not(None),
            Shop.longitude.is_not(None),
            distance_expr <= settings.feed_radius_km * 1000,
        )
        .order_by(
            Shop.rating_avg.desc(),
            Shop.rating_count.desc(),
            distance_expr.asc(),
            Shop.shop_name.asc(),
        )
        .limit(settings.feed_max_items_per_section)
    )
    rows = (await db.execute(query)).all()
    shops = [shop for shop, _distance in rows]
    counts_by_shop = await count_active_products_by_shop_ids(db, [shop.id for shop in shops])
    filtered = [
        FeedShopItemResponse(
            id=shop.id,
            shop_name=shop.shop_name,
            rating_avg=shop.rating_avg,
            product_count=counts_by_shop.get(shop.id, 0),
            distance_km=_distance_km(distance),
            logo_url=shop.logo_url,
        )
        for shop, distance in rows
        if counts_by_shop.get(shop.id, 0) > 0
    ]
    filtered.sort(
        key=lambda shop: (
            -shop.rating_avg,
            -shop.product_count,
            shop.distance_km if shop.distance_km is not None else 999999,
            shop.shop_name,
        )
    )
    return filtered[: settings.feed_max_items_per_section]


async def build_home_feed(
    db: AsyncSession,
    *,
    user: User,
    lat: float,
    lng: float,
) -> HomeFeedResponse:
    per_te, vicino_a_te, per_categoria, negozi_evidenza = await asyncio.gather(
        get_personalized_products(db, user=user, lat=lat, lng=lng),
        get_nearby_products(db, lat=lat, lng=lng),
        get_category_sections(db, lat=lat, lng=lng),
        get_featured_shops(db, lat=lat, lng=lng),
    )
    return HomeFeedResponse(
        per_te=per_te,
        vicino_a_te=vicino_a_te,
        per_categoria=per_categoria,
        negozi_evidenza=negozi_evidenza,
    )


async def get_products_by_tag_feed(
    db: AsyncSession,
    *,
    slug: str,
    lat: float | None,
    lng: float | None,
    radius_km: float | None,
    limit: int,
    offset: int,
) -> FeedProductListResponse:
    query = apply_product_public_filters(
        _product_query_base(),
        tag_slug=slug,
        search=None,
        price_min=None,
        price_max=None,
        brand=None,
        is_handmade=None,
    )
    query, distance_expr = apply_product_distance(
        query,
        lat=lat,
        lng=lng,
        radius_km=radius_km if radius_km is not None else settings.default_search_radius_km,
    )
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    rows = (
        await db.execute(
            apply_product_sorting(query, sort_by="distance", distance_expr=distance_expr)
            .offset(offset)
            .limit(limit)
        )
    ).unique().all()
    items = []
    for row in rows:
        if distance_expr is None:
            product = row[0]
            distance = None
        else:
            product, distance = row
        items.append(
            serialize_feed_product(product, distance_meters=distance)
        )
    return FeedProductListResponse(items=items, total=total)


async def get_products_by_shop_feed(
    db: AsyncSession,
    *,
    shop_id: uuid.UUID,
    tag_slug: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> FeedProductListResponse:
    query = apply_product_public_filters(
        _product_query_base(),
        tag_slug=tag_slug,
        search=search,
        price_min=None,
        price_max=None,
        brand=None,
        is_handmade=None,
        shop_id=shop_id,
    )
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    rows = (
        await db.execute(
            apply_product_sorting(query, sort_by=None, distance_expr=None)
            .offset(offset)
            .limit(limit)
        )
    ).unique().all()
    items = [
        serialize_feed_product(row[0], distance_meters=None)
        for row in rows
    ]
    return FeedProductListResponse(items=items, total=total)
