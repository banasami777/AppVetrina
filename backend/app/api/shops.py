import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_shop
from app.database import get_db
from app.models.shop import Shop
from app.schemas.shop import ShopDetailResponse, ShopMeResponse, ShopSummaryResponse, ShopUpdateRequest
from app.services.geocoding import geocode_address
from app.services.products import (
    count_active_products_by_shop_ids,
    get_latest_public_products_for_shop,
    serialize_shop_product_preview,
)
from app.services.shops import (
    apply_distance_filters,
    apply_shop_filters,
    get_tags_by_shop_ids,
    replace_shop_tags,
    serialize_shop_detail,
    serialize_shop_me,
    serialize_shop_summary,
)


router = APIRouter(prefix="/shops", tags=["shops"])


@router.get("", response_model=list[ShopSummaryResponse])
async def list_shops(
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    radius_km: float | None = Query(default=None, gt=0),
    db: AsyncSession = Depends(get_db),
) -> list[ShopSummaryResponse]:
    query = apply_shop_filters(
        select(Shop).order_by(Shop.shop_name.asc()),
        search=search,
        tag_slug=tag,
    )
    query, distance_expr = apply_distance_filters(
        query,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
    )
    result = await db.execute(query)
    rows = result.unique().all()

    shops: list[Shop] = []
    distances_by_shop_id: dict[uuid.UUID, float | None] = {}
    for row in rows:
        if distance_expr is None:
            shop = row[0]
            distance = None
        else:
            shop, distance = row
        shops.append(shop)
        distances_by_shop_id[shop.id] = distance

    shop_ids = [shop.id for shop in shops]
    tags_map = await get_tags_by_shop_ids(db, shop_ids)
    counts_map = await count_active_products_by_shop_ids(db, shop_ids)
    return [
        serialize_shop_summary(
            shop,
            tags_map.get(shop.id, []),
            product_count=counts_map.get(shop.id, 0),
            distance_meters=distances_by_shop_id.get(shop.id),
        )
        for shop in shops
    ]


@router.get("/me", response_model=ShopMeResponse)
async def get_my_shop(
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopMeResponse:
    tags_map = await get_tags_by_shop_ids(db, [current_shop.id])
    return serialize_shop_me(current_shop, tags_map.get(current_shop.id, []))


@router.patch("/me", response_model=ShopMeResponse)
async def update_my_shop(
    payload: ShopUpdateRequest,
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopMeResponse:
    update_data = payload.model_dump(exclude_unset=True, exclude={"tag_ids"})
    if (
        "address" in update_data
        and "latitude" not in update_data
        and "longitude" not in update_data
        and update_data["address"]
    ):
        geocoded = await geocode_address(update_data["address"])
        if geocoded is not None:
            update_data["latitude"], update_data["longitude"] = geocoded

    for field_name, value in update_data.items():
        setattr(current_shop, field_name, value)

    tags = await get_tags_by_shop_ids(db, [current_shop.id])
    current_tags = tags.get(current_shop.id, [])
    if payload.tag_ids is not None:
        try:
            current_tags = await replace_shop_tags(db, current_shop.id, payload.tag_ids)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await db.commit()
    await db.refresh(current_shop)
    return serialize_shop_me(current_shop, current_tags)


@router.get("/{shop_id}", response_model=ShopDetailResponse)
async def get_shop_detail(
    shop_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ShopDetailResponse:
    result = await db.execute(select(Shop).where(Shop.id == shop_id, Shop.is_active.is_(True)))
    shop = result.scalar_one_or_none()
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

    tags_map = await get_tags_by_shop_ids(db, [shop.id])
    product_count = (await count_active_products_by_shop_ids(db, [shop.id])).get(shop.id, 0)
    latest_products = await get_latest_public_products_for_shop(db, shop.id, limit=4)
    return serialize_shop_detail(
        shop,
        tags_map.get(shop.id, []),
        product_count=product_count,
        latest_products=[serialize_shop_product_preview(product) for product in latest_products],
    )
