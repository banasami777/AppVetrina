import re
import uuid
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.request import ProductRequest
from app.models.review import Review
from app.models.shop import Shop
from app.models.user import User
from app.schemas.review import ReviewResponse
from app.services.requests import utcnow


settings = get_settings()


def sanitize_comment(comment: str | None) -> str | None:
    if comment is None:
        return None
    without_html = re.sub(r"<[^>]+>", "", comment)
    normalized = without_html.strip()
    return normalized or None


async def get_reviewable_request(
    db: AsyncSession,
    *,
    request_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ProductRequest:
    result = await db.execute(
        select(ProductRequest)
        .options(selectinload(ProductRequest.user))
        .where(ProductRequest.id == request_id, ProductRequest.user_id == user_id)
    )
    request = result.scalar_one_or_none()
    if request is None:
        raise ValueError("Request not found")
    if request.status != "picked_up" or request.picked_up_at is None:
        raise ValueError("Request is not eligible for review")
    if request.picked_up_at + timedelta(days=settings.review_window_days) < utcnow():
        raise ValueError("Review window has expired")

    existing_review = await db.execute(
        select(Review.id).where(Review.request_id == request.id)
    )
    if existing_review.scalar_one_or_none() is not None:
        raise ValueError("Review already exists for this request")

    return request


async def create_review(
    db: AsyncSession,
    *,
    request: ProductRequest,
    user: User,
    rating: int,
    comment: str | None,
) -> Review:
    review = Review(
        request_id=request.id,
        user_id=user.id,
        shop_id=request.shop_id,
        rating=rating,
        comment=sanitize_comment(comment),
    )
    db.add(review)
    await db.flush()
    await update_shop_review_metrics(db, request.shop_id)
    await db.flush()
    loaded = await get_review_with_relations(db, review.id)
    assert loaded is not None
    return loaded


async def get_review_with_relations(db: AsyncSession, review_id: uuid.UUID) -> Review | None:
    result = await db.execute(
        select(Review)
        .options(selectinload(Review.user))
        .where(Review.id == review_id)
    )
    return result.scalar_one_or_none()


async def list_shop_reviews(
    db: AsyncSession,
    *,
    shop_id: uuid.UUID,
    limit: int,
    offset: int,
) -> tuple[list[Review], int]:
    query = (
        select(Review)
        .options(selectinload(Review.user))
        .where(Review.shop_id == shop_id)
    )
    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total = int((await db.execute(count_query)).scalar_one())
    result = await db.execute(
        query.order_by(Review.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().all()), total


async def update_shop_review_metrics(db: AsyncSession, shop_id: uuid.UUID) -> None:
    review_stats = await db.execute(
        select(func.count(Review.id), func.avg(Review.rating)).where(Review.shop_id == shop_id)
    )
    rating_count, rating_avg = review_stats.one()
    await db.execute(
        update(Shop)
        .where(Shop.id == shop_id)
        .values(
            rating_count=int(rating_count or 0),
            rating_avg=float(rating_avg or 0),
        )
    )


def serialize_review(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        request_id=review.request_id,
        rating=review.rating,
        comment=review.comment,
        user_name=review.user.full_name,
        created_at=review.created_at,
    )
