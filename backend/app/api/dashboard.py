from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_shop
from app.database import get_db
from app.models.shop import Shop
from app.schemas.dashboard import ShopStatsResponse, ShopWeeklyStatsResponse
from app.services.dashboard import get_shop_stats, get_shop_weekly_stats


router = APIRouter(prefix="/shops/me/stats", tags=["shop-stats"])


@router.get("", response_model=ShopStatsResponse)
async def shop_stats(
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopStatsResponse:
    return await get_shop_stats(db, current_shop.id)


@router.get("/weekly", response_model=ShopWeeklyStatsResponse)
async def shop_weekly_stats(
    weeks: int = Query(default=8, ge=4, le=12),
    current_shop: Shop = Depends(get_current_shop),
    db: AsyncSession = Depends(get_db),
) -> ShopWeeklyStatsResponse:
    return await get_shop_weekly_stats(db, current_shop.id, weeks=weeks)
