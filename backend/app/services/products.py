import uuid
from collections.abc import Sequence

from sqlalchemy import Select, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Product, ProductImage, ProductVariant
from app.models.shop import Shop
from app.models.tag import Tag
from app.schemas.product import (
    ProductDetailResponse,
    ProductImageResponse,
    ProductListItemResponse,
    ProductMerchantListItemResponse,
    ProductPreviewResponse,
    ProductVariantResponse,
)
from app.schemas.shop import ShopProductPreviewResponse
from app.services.shops import build_distance_expression, serialize_shop_summary


def product_public_load_options():
    return (
        selectinload(Product.images),
        selectinload(Product.variants),
        selectinload(Product.shop),
        selectinload(Product.tag),
    )


def product_merchant_load_options():
    return (
        selectinload(Product.images),
        selectinload(Product.variants),
        selectinload(Product.shop),
        selectinload(Product.tag),
    )


async def validate_product_tag(db: AsyncSession, tag_id: uuid.UUID) -> Tag:
    result = await db.execute(select(Tag).where(Tag.id == tag_id))
    tag = result.scalar_one_or_none()
    if tag is None:
        raise ValueError("Tag not found")
    return tag


def build_product_search_clause(search: str | None):
    if not search or not search.strip():
        return None
    normalized = search.strip()
    vector = func.to_tsvector(
        "italian",
        Product.name + func.coalesce(literal(" ") + Product.description, literal("")),
    )
    query = func.plainto_tsquery("italian", normalized)
    return or_(
        vector.op("@@")(query),
        Product.name.ilike(f"%{normalized}%"),
        Product.description.ilike(f"%{normalized}%"),
    )


def apply_product_public_filters(
    query: Select,
    *,
    tag_slug: str | None,
    search: str | None,
    price_min: int | None,
    price_max: int | None,
    brand: str | None,
    is_handmade: bool | None,
    shop_id: uuid.UUID | None = None,
) -> Select:
    filtered = query.join(Shop, Shop.id == Product.shop_id).join(Tag, Tag.id == Product.tag_id)
    filtered = filtered.where(
        Product.is_active.is_(True),
        Product.is_available.is_(True),
        Shop.is_active.is_(True),
    )
    if shop_id is not None:
        filtered = filtered.where(Product.shop_id == shop_id)
    if tag_slug:
        filtered = filtered.where(Tag.slug == tag_slug.strip().lower())
    search_clause = build_product_search_clause(search)
    if search_clause is not None:
        filtered = filtered.where(search_clause)
    if price_min is not None:
        filtered = filtered.where(Product.price_cents >= price_min)
    if price_max is not None:
        filtered = filtered.where(Product.price_cents <= price_max)
    if brand:
        filtered = filtered.where(Product.brand.ilike(f"%{brand.strip()}%"))
    if is_handmade is not None:
        filtered = filtered.where(Product.is_handmade.is_(is_handmade))
    return filtered


def apply_product_merchant_filters(
    query: Select,
    *,
    shop_id: uuid.UUID,
    tag_slug: str | None,
    search: str | None,
    is_available: bool | None,
) -> Select:
    filtered = query.join(Tag, Tag.id == Product.tag_id).where(Product.shop_id == shop_id)
    if tag_slug:
        filtered = filtered.where(Tag.slug == tag_slug.strip().lower())
    search_clause = build_product_search_clause(search)
    if search_clause is not None:
        filtered = filtered.where(search_clause)
    if is_available is not None:
        filtered = filtered.where(Product.is_available.is_(is_available))
    return filtered


def apply_product_distance(
    query: Select,
    *,
    lat: float | None,
    lng: float | None,
    radius_km: float | None,
) -> tuple[Select, object | None]:
    if lat is None or lng is None:
        return query, None
    distance_expr = build_distance_expression(lat, lng).label("distance_meters")
    filtered = query.where(Shop.latitude.is_not(None), Shop.longitude.is_not(None)).add_columns(distance_expr)
    if radius_km is not None:
        filtered = filtered.where(distance_expr <= radius_km * 1000)
    return filtered, distance_expr


def apply_product_sorting(query: Select, *, sort_by: str | None, distance_expr) -> Select:
    if sort_by == "price_asc":
        return query.order_by(Product.price_cents.asc(), Product.name.asc())
    if sort_by == "price_desc":
        return query.order_by(Product.price_cents.desc(), Product.name.asc())
    if sort_by == "popular":
        return query.order_by(Product.booking_count.desc(), Product.view_count.desc(), Product.name.asc())
    if sort_by == "distance" and distance_expr is not None:
        return query.order_by(distance_expr.asc(), Product.name.asc())
    if distance_expr is not None:
        return query.order_by(distance_expr.asc(), Product.name.asc())
    return query.order_by(Product.sort_order.asc(), Product.created_at.desc(), Product.name.asc())


def serialize_product_preview(product: Product) -> ProductPreviewResponse:
    first_image = product.images[0] if product.images else None
    return ProductPreviewResponse(
        id=product.id,
        name=product.name,
        price_cents=product.price_cents,
        is_available=product.is_available,
        image=serialize_product_image(first_image) if first_image else None,
    )


def serialize_shop_product_preview(product: Product) -> ShopProductPreviewResponse:
    first_image = product.images[0] if product.images else None
    return ShopProductPreviewResponse(
        id=product.id,
        name=product.name,
        price_cents=product.price_cents,
        is_available=product.is_available,
        image_url=first_image.image_url if first_image else None,
    )


def serialize_product_image(image: ProductImage) -> ProductImageResponse:
    return ProductImageResponse.model_validate(image)


def serialize_product_variant(variant: ProductVariant) -> ProductVariantResponse:
    return ProductVariantResponse.model_validate(variant)


def serialize_product_merchant_item(product: Product) -> ProductMerchantListItemResponse:
    return ProductMerchantListItemResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        brand=product.brand,
        is_handmade=product.is_handmade,
        price_cents=product.price_cents,
        has_variants=product.has_variants,
        isbn=product.isbn,
        ean=product.ean,
        is_available=product.is_available,
        is_active=product.is_active,
        sort_order=product.sort_order,
        view_count=product.view_count,
        booking_count=product.booking_count,
        created_at=product.created_at,
        updated_at=product.updated_at,
        tag=product.tag,
        images=[serialize_product_image(image) for image in product.images],
        variants=[serialize_product_variant(variant) for variant in product.variants],
    )


def serialize_product_public_item(
    product: Product,
    *,
    shop_tags: Sequence[Tag],
    distance_meters: float | None = None,
) -> ProductListItemResponse:
    first_image = product.images[0] if product.images else None
    return ProductListItemResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        brand=product.brand,
        is_handmade=product.is_handmade,
        price_cents=product.price_cents,
        has_variants=product.has_variants,
        is_available=product.is_available,
        image=serialize_product_image(first_image) if first_image else None,
        shop=serialize_shop_summary(product.shop, list(shop_tags), product_count=0, distance_meters=distance_meters),
        tag=product.tag,
        distance_meters=distance_meters,
    )


def serialize_product_detail(
    product: Product,
    *,
    shop_tags: Sequence[Tag],
    distance_meters: float | None = None,
    product_count: int = 0,
) -> ProductDetailResponse:
    return ProductDetailResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        brand=product.brand,
        is_handmade=product.is_handmade,
        price_cents=product.price_cents,
        has_variants=product.has_variants,
        isbn=product.isbn,
        ean=product.ean,
        is_available=product.is_available,
        view_count=product.view_count,
        booking_count=product.booking_count,
        created_at=product.created_at,
        updated_at=product.updated_at,
        images=[serialize_product_image(image) for image in product.images],
        variants=[serialize_product_variant(variant) for variant in product.variants],
        shop=serialize_shop_summary(
            product.shop,
            list(shop_tags),
            product_count=product_count,
            distance_meters=distance_meters,
        ),
        tag=product.tag,
        distance_meters=distance_meters,
    )


async def count_active_products_by_shop_ids(
    db: AsyncSession,
    shop_ids: Sequence[uuid.UUID],
) -> dict[uuid.UUID, int]:
    if not shop_ids:
        return {}
    result = await db.execute(
        select(Product.shop_id, func.count(Product.id))
        .where(Product.shop_id.in_(shop_ids), Product.is_active.is_(True))
        .group_by(Product.shop_id)
    )
    return {shop_id: total for shop_id, total in result.all()}


async def get_latest_public_products_for_shop(
    db: AsyncSession,
    shop_id: uuid.UUID,
    *,
    limit: int = 4,
) -> list[Product]:
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.images))
        .where(
            Product.shop_id == shop_id,
            Product.is_active.is_(True),
            Product.is_available.is_(True),
        )
        .order_by(Product.created_at.desc(), Product.sort_order.asc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def increment_product_view_count(db: AsyncSession, product_id: uuid.UUID) -> None:
    await db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(view_count=Product.view_count + 1)
    )
