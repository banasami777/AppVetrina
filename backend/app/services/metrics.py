import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.request import ProductRequest
from app.models.shop import Shop


async def update_shop_response_metrics(db: AsyncSession, shop_id: uuid.UUID) -> None:
    total_confirmed = int(
        (
            await db.execute(
                select(func.count(ProductRequest.id)).where(
                    ProductRequest.shop_id == shop_id,
                    ProductRequest.status == "confirmed",
                )
            )
        ).scalar_one()
    )
    recent_response_times = (
        select(ProductRequest.response_time_minutes)
        .where(
            ProductRequest.shop_id == shop_id,
            ProductRequest.responded_at.is_not(None),
            ProductRequest.response_time_minutes.is_not(None),
        )
        .order_by(ProductRequest.responded_at.desc())
        .limit(50)
        .subquery()
    )
    avg_response_minutes = (
        await db.execute(
            select(func.avg(recent_response_times.c.response_time_minutes))
        )
    ).scalar_one()

    shop = (
        await db.execute(select(Shop).where(Shop.id == shop_id))
    ).scalar_one()
    shop.total_confirmed = total_confirmed
    shop.avg_response_minutes = float(avg_response_minutes or 0)
