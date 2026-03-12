import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.feed import FeedProductListResponse, HomeFeedResponse
from app.services.recommendations import (
    build_home_feed,
    get_products_by_shop_feed,
    get_products_by_tag_feed,
    resolve_user_location,
)


router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("/home", response_model=HomeFeedResponse)
async def get_home_feed(
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HomeFeedResponse:
    try:
        resolved_lat, resolved_lng = await resolve_user_location(
            user=current_user,
            lat=lat,
            lng=lng,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location is required. Provide lat/lng or save them in profile.",
        ) from exc

    return await build_home_feed(
        db,
        user=current_user,
        lat=resolved_lat,
        lng=resolved_lng,
    )


@router.get("/by-tag/{slug}", response_model=FeedProductListResponse)
async def get_feed_by_tag(
    slug: str,
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    radius_km: float | None = Query(default=None, gt=0),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> FeedProductListResponse:
    return await get_products_by_tag_feed(
        db,
        slug=slug,
        lat=lat,
        lng=lng,
        radius_km=radius_km,
        limit=limit,
        offset=offset,
    )


@router.get("/by-shop/{shop_id}", response_model=FeedProductListResponse)
async def get_feed_by_shop(
    shop_id: uuid.UUID,
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> FeedProductListResponse:
    return await get_products_by_shop_feed(
        db,
        shop_id=shop_id,
        tag_slug=tag,
        search=search,
        limit=limit,
        offset=offset,
    )
