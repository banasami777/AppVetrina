import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_shop
from app.database import get_db
from app.models.product import Product, ProductImage, ProductVariant
from app.models.shop import Shop
from app.schemas.product import (
    ProductCreateRequest,
    ProductDetailResponse,
    ProductImageReorderRequest,
    ProductImageResponse,
    ProductListResponse,
    ProductMerchantListResponse,
    ProductUpdateRequest,
    ProductVariantCreateRequest,
    ProductVariantResponse,
    ProductVariantUpdateRequest,
)
from app.services.products import (
    apply_product_distance,
    apply_product_merchant_filters,
    apply_product_public_filters,
    apply_product_sorting,
    count_active_products_by_shop_ids,
    increment_product_view_count,
    product_merchant_load_options,
    product_public_load_options,
    serialize_product_detail,
    serialize_product_image,
    serialize_product_merchant_item,
    serialize_product_public_item,
    serialize_product_variant,
    validate_product_tag,
)
from app.services.shops import build_distance_expression, get_tags_by_shop_ids
from app.services.storage import StorageConfigurationError, delete_public_file, upload_product_image


router = APIRouter(tags=["products"])


async def _get_shop_product_or_404(
    db: AsyncSession,
    *,
    shop_id: uuid.UUID,
    product_id: uuid.UUID,
) -> Product:
    result = await db.execute(
        select(Product)
        .options(*product_merchant_load_options())
        .where(Product.id == product_id, Product.shop_id == shop_id)
    )
    product = result.scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


async def _ensure_product_image_limit(product: Product) -> None:
    if len(product.images) >= 5:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product already has 5 images")


@router.post("/shops/me/products", response_model=ProductDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_my_product(
    payload: ProductCreateRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    try:
        await validate_product_tag(db, payload.tag_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    product = Product(
        shop_id=current_shop.id,
        tag_id=payload.tag_id,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        brand=payload.brand.strip() if payload.brand else None,
        is_handmade=payload.is_handmade or False,
        price_cents=payload.price_cents,
        has_variants=payload.has_variants or False,
        isbn=payload.isbn.strip() if payload.isbn else None,
        ean=payload.ean.strip() if payload.ean else None,
    )
    db.add(product)
    await db.flush()
    await db.commit()
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product.id)

    shop_tags = (await get_tags_by_shop_ids(db, [current_shop.id])).get(current_shop.id, [])
    total_counts = await count_active_products_by_shop_ids(db, [current_shop.id])
    return serialize_product_detail(
        product,
        shop_tags=shop_tags,
        product_count=total_counts.get(current_shop.id, 0),
        distance_meters=None,
    )


@router.get("/shops/me/products", response_model=ProductMerchantListResponse)
async def list_my_products(
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    is_available: bool | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductMerchantListResponse:
    base_query = apply_product_merchant_filters(
        select(Product).options(*product_merchant_load_options()),
        shop_id=current_shop.id,
        tag_slug=tag,
        search=search,
        is_available=is_available,
    )
    count_query = select(func.count()).select_from(base_query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        base_query.order_by(Product.sort_order.asc(), Product.created_at.desc()).offset(offset).limit(limit)
    )
    products = list(result.scalars().unique().all())
    return ProductMerchantListResponse(
        items=[serialize_product_merchant_item(product) for product in products],
        total=total,
    )


@router.get("/shops/me/products/{product_id}", response_model=ProductDetailResponse)
async def get_my_product(
    product_id: uuid.UUID,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    shop_tags = (await get_tags_by_shop_ids(db, [current_shop.id])).get(current_shop.id, [])
    total_counts = await count_active_products_by_shop_ids(db, [current_shop.id])
    return serialize_product_detail(
        product,
        shop_tags=shop_tags,
        product_count=total_counts.get(current_shop.id, 0),
    )


@router.patch("/shops/me/products/{product_id}", response_model=ProductDetailResponse)
async def update_my_product(
    product_id: uuid.UUID,
    payload: ProductUpdateRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)

    update_data = payload.model_dump(exclude_unset=True)
    if "tag_id" in update_data:
        try:
            await validate_product_tag(db, update_data["tag_id"])
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    for field_name, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(product, field_name, value)

    await db.flush()
    await db.commit()
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product.id)
    shop_tags = (await get_tags_by_shop_ids(db, [current_shop.id])).get(current_shop.id, [])
    total_counts = await count_active_products_by_shop_ids(db, [current_shop.id])
    return serialize_product_detail(
        product,
        shop_tags=shop_tags,
        product_count=total_counts.get(current_shop.id, 0),
    )


@router.delete("/shops/me/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_product(
    product_id: uuid.UUID,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> Response:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    product.is_active = False
    await db.flush()
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/shops/me/products/{product_id}/images", response_model=ProductImageResponse, status_code=status.HTTP_201_CREATED)
async def upload_my_product_image(
    product_id: uuid.UUID,
    file: UploadFile = File(...),
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductImageResponse:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    await _ensure_product_image_limit(product)

    raw_bytes = await file.read()
    try:
        uploaded = await upload_product_image(
            shop_id=current_shop.id,
            product_id=product.id,
            raw_bytes=raw_bytes,
            content_type=file.content_type or "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except StorageConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    image = ProductImage(
        product_id=product.id,
        image_url=uploaded.image_url,
        thumbnail_url=uploaded.thumbnail_url,
        sort_order=len(product.images),
    )
    db.add(image)
    await db.flush()
    await db.commit()
    await db.refresh(image)
    return serialize_product_image(image)


@router.delete("/shops/me/products/{product_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_product_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> Response:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    image = next((item for item in product.images if item.id == image_id), None)
    if image is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found")

    await delete_public_file(image.image_url)
    await delete_public_file(image.thumbnail_url)
    await db.delete(image)
    await db.flush()

    remaining = sorted(
        [item for item in product.images if item.id != image.id],
        key=lambda item: item.sort_order,
    )
    for index, item in enumerate(remaining):
        item.sort_order = index
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/shops/me/products/{product_id}/images/reorder", response_model=list[ProductImageResponse])
async def reorder_my_product_images(
    product_id: uuid.UUID,
    payload: ProductImageReorderRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> list[ProductImageResponse]:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    existing_ids = {image.id for image in product.images}
    incoming_ids = set(payload.image_ids)
    if existing_ids != incoming_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="image_ids must match existing product images exactly",
        )
    order_map = {image_id: index for index, image_id in enumerate(payload.image_ids)}
    for image in product.images:
        image.sort_order = order_map[image.id]
    await db.flush()
    await db.commit()
    ordered = sorted(product.images, key=lambda item: item.sort_order)
    return [serialize_product_image(image) for image in ordered]


@router.post("/shops/me/products/{product_id}/variants", response_model=ProductVariantResponse, status_code=status.HTTP_201_CREATED)
async def create_my_product_variant(
    product_id: uuid.UUID,
    payload: ProductVariantCreateRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductVariantResponse:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    product.has_variants = True
    variant = ProductVariant(
        product_id=product.id,
        label=payload.label.strip(),
        variant_type=payload.variant_type,
        price_cents_override=payload.price_cents_override,
        is_available=payload.is_available,
        sort_order=len(product.variants),
    )
    db.add(variant)
    await db.flush()
    await db.commit()
    await db.refresh(variant)
    return serialize_product_variant(variant)


@router.patch("/shops/me/products/{product_id}/variants/{variant_id}", response_model=ProductVariantResponse)
async def update_my_product_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    payload: ProductVariantUpdateRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ProductVariantResponse:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    variant = next((item for item in product.variants if item.id == variant_id), None)
    if variant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Variant not found")
    for field_name, value in payload.model_dump(exclude_unset=True).items():
        if isinstance(value, str):
            value = value.strip()
        setattr(variant, field_name, value)
    await db.flush()
    await db.commit()
    await db.refresh(variant)
    return serialize_product_variant(variant)


@router.delete("/shops/me/products/{product_id}/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_product_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> Response:
    product = await _get_shop_product_or_404(db, shop_id=current_shop.id, product_id=product_id)
    variant = next((item for item in product.variants if item.id == variant_id), None)
    if variant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Variant not found")
    await db.delete(variant)
    await db.flush()
    remaining = sorted(
        [item for item in product.variants if item.id != variant.id],
        key=lambda item: item.sort_order,
    )
    for index, item in enumerate(remaining):
        item.sort_order = index
    product.has_variants = bool(remaining)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/products", response_model=ProductListResponse)
async def list_public_products(
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    radius_km: float | None = Query(default=None, gt=0),
    price_min: int | None = Query(default=None, ge=0),
    price_max: int | None = Query(default=None, ge=0),
    brand: str | None = Query(default=None),
    is_handmade: bool | None = Query(default=None),
    sort_by: str | None = Query(default=None, pattern="^(distance|price_asc|price_desc|popular)?$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> ProductListResponse:
    base_query = apply_product_public_filters(
        select(Product).options(*product_public_load_options()),
        tag_slug=tag,
        search=search,
        price_min=price_min,
        price_max=price_max,
        brand=brand,
        is_handmade=is_handmade,
    )
    base_query, distance_expr = apply_product_distance(
        base_query,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
    )
    count_query = select(func.count()).select_from(base_query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        apply_product_sorting(base_query, sort_by=sort_by, distance_expr=distance_expr)
        .offset(offset)
        .limit(limit)
    )
    rows = result.unique().all()

    products: list[Product] = []
    distances_by_shop_id: dict[uuid.UUID, float | None] = {}
    for row in rows:
        if distance_expr is None:
            product = row[0]
            distance = None
        else:
            product, distance = row
        products.append(product)
        distances_by_shop_id[product.id] = distance

    shop_ids = [product.shop_id for product in products]
    tags_map = await get_tags_by_shop_ids(db, shop_ids)
    counts_map = await count_active_products_by_shop_ids(db, shop_ids)
    items = []
    for product in products:
        item = serialize_product_public_item(
            product,
            shop_tags=tags_map.get(product.shop_id, []),
            distance_meters=distances_by_shop_id.get(product.id),
        )
        item.shop.product_count = counts_map.get(product.shop_id, 0)
        items.append(item)
    return ProductListResponse(items=items, total=total)


@router.get("/products/{product_id}", response_model=ProductDetailResponse)
async def get_public_product_detail(
    product_id: uuid.UUID,
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    result = await db.execute(
        select(Product)
        .options(*product_public_load_options())
        .join(Shop, Shop.id == Product.shop_id)
        .where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.is_available.is_(True),
            Shop.is_active.is_(True),
        )
    )
    product = result.scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    distance = None
    if lat is not None and lng is not None and product.shop.latitude is not None and product.shop.longitude is not None:
        distance = (
            await db.execute(
                select(build_distance_expression(lat, lng))
                .select_from(Shop)
                .where(Shop.id == product.shop_id)
            )
        ).scalar_one()

    await increment_product_view_count(db, product.id)
    await db.flush()
    await db.commit()
    await db.refresh(product)

    shop_tags = (await get_tags_by_shop_ids(db, [product.shop_id])).get(product.shop_id, [])
    product_counts = await count_active_products_by_shop_ids(db, [product.shop_id])
    return serialize_product_detail(
        product,
        shop_tags=shop_tags,
        distance_meters=distance,
        product_count=product_counts.get(product.shop_id, 0),
    )


@router.get("/shops/{shop_id}/products", response_model=ProductListResponse)
async def list_public_shop_products(
    shop_id: uuid.UUID,
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> ProductListResponse:
    shop = (
        await db.execute(select(Shop).where(Shop.id == shop_id, Shop.is_active.is_(True)))
    ).scalar_one_or_none()
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

    base_query = apply_product_public_filters(
        select(Product).options(*product_public_load_options()),
        tag_slug=tag,
        search=search,
        price_min=None,
        price_max=None,
        brand=None,
        is_handmade=None,
        shop_id=shop_id,
    )
    count_query = select(func.count()).select_from(base_query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        base_query.order_by(Product.sort_order.asc(), Product.created_at.desc()).offset(offset).limit(limit)
    )
    products = list(result.scalars().unique().all())
    shop_tags = (await get_tags_by_shop_ids(db, [shop_id])).get(shop_id, [])
    product_counts = await count_active_products_by_shop_ids(db, [shop_id])
    items = [
        serialize_product_public_item(product, shop_tags=shop_tags, distance_meters=None)
        for product in products
    ]
    for item in items:
        item.shop.product_count = product_counts.get(shop_id, 0)
    return ProductListResponse(items=items, total=total)
