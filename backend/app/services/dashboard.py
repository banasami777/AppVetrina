import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product, ProductImage
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.tag import Tag
from app.schemas.dashboard import (
    ShopStatsResponse,
    ShopTagDistributionItem,
    ShopTopProductItem,
    ShopWeeklyStatsItem,
    ShopWeeklyStatsResponse,
)


def _week_start(reference: date) -> date:
    return reference - timedelta(days=reference.weekday())


async def get_shop_stats(db: AsyncSession, shop_id: uuid.UUID) -> ShopStatsResponse:
    shop = (
        await db.execute(select(Shop).where(Shop.id == shop_id))
    ).scalar_one()

    pending_requests = int(
        (
            await db.execute(
                select(func.count(ProductRequest.id)).where(
                    ProductRequest.shop_id == shop_id,
                    ProductRequest.status == "pending",
                )
            )
        ).scalar_one()
    )

    confirm_rate = (shop.total_confirmed / shop.total_requests * 100) if shop.total_requests else 0.0
    pickup_rate = (shop.total_completed / shop.total_confirmed * 100) if shop.total_confirmed else 0.0

    return ShopStatsResponse(
        total_requests=shop.total_requests,
        total_confirmed=shop.total_confirmed,
        total_completed=shop.total_completed,
        pending_requests=pending_requests,
        avg_response_minutes=round(float(shop.avg_response_minutes or 0), 2),
        confirm_rate=round(confirm_rate, 2),
        pickup_rate=round(pickup_rate, 2),
        rating_avg=round(float(shop.rating_avg or 0), 2),
        rating_count=shop.rating_count,
    )


async def get_shop_weekly_stats(
    db: AsyncSession,
    shop_id: uuid.UUID,
    weeks: int = 8,
) -> ShopWeeklyStatsResponse:
    today = datetime.now(UTC).date()
    current_week_start = _week_start(today)
    earliest_week_start = current_week_start - timedelta(weeks=weeks - 1)

    result = await db.execute(
        select(ProductRequest.created_at)
        .where(
            ProductRequest.shop_id == shop_id,
            ProductRequest.created_at >= datetime.combine(earliest_week_start, datetime.min.time(), UTC),
        )
        .order_by(ProductRequest.created_at.asc())
    )
    created_dates = [row.date() for row in result.scalars().all()]

    counts: dict[date, int] = {}
    for created_date in created_dates:
        bucket = _week_start(created_date)
        counts[bucket] = counts.get(bucket, 0) + 1

    items: list[ShopWeeklyStatsItem] = []
    for index in range(weeks):
        week_start = earliest_week_start + timedelta(weeks=index)
        items.append(
            ShopWeeklyStatsItem(
                week_start=week_start,
                week_label=week_start.strftime("%d %b"),
                request_count=counts.get(week_start, 0),
            )
        )

    tag_distribution_rows = (
        await db.execute(
            select(
                Tag.slug,
                Tag.name_it,
                func.count(ProductRequest.id).label("request_count"),
            )
            .join(ProductRequest, ProductRequest.tag_id == Tag.id)
            .where(ProductRequest.shop_id == shop_id)
            .group_by(Tag.slug, Tag.name_it)
            .order_by(func.count(ProductRequest.id).desc(), Tag.name_it.asc())
        )
    ).all()

    top_products_rows = (
        await db.execute(
            select(
                Product.id,
                Product.name,
                Product.booking_count,
                ProductImage.image_url,
            )
            .outerjoin(
                ProductImage,
                (ProductImage.product_id == Product.id) & (ProductImage.sort_order == 0),
            )
            .where(
                Product.shop_id == shop_id,
                Product.is_active.is_(True),
                Product.booking_count > 0,
            )
            .order_by(Product.booking_count.desc(), Product.created_at.desc())
            .limit(5)
        )
    ).all()

    zero_booking_rows = (
        await db.execute(
            select(
                Product.id,
                Product.name,
                Product.booking_count,
                ProductImage.image_url,
            )
            .outerjoin(
                ProductImage,
                (ProductImage.product_id == Product.id) & (ProductImage.sort_order == 0),
            )
            .where(
                Product.shop_id == shop_id,
                Product.is_active.is_(True),
                Product.booking_count == 0,
            )
            .order_by(Product.created_at.desc())
            .limit(5)
        )
    ).all()

    return ShopWeeklyStatsResponse(
        items=items,
        tag_distribution=[
            ShopTagDistributionItem(
                tag_slug=row.slug,
                tag_name=row.name_it,
                request_count=int(row.request_count),
            )
            for row in tag_distribution_rows
        ],
        top_products=[
            ShopTopProductItem(
                product_id=str(row.id),
                product_name=row.name,
                booking_count=row.booking_count,
                image_url=row.image_url,
            )
            for row in top_products_rows
        ],
        zero_booking_products=[
            ShopTopProductItem(
                product_id=str(row.id),
                product_name=row.name,
                booking_count=row.booking_count,
                image_url=row.image_url,
            )
            for row in zero_booking_rows
        ],
    )
