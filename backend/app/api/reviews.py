import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.review import ReviewCreateRequest, ReviewListResponse, ReviewResponse
from app.services.notifications import dispatch_shop_new_review_notification, schedule_notification
from app.services.reviews import (
    create_review,
    get_reviewable_request,
    list_shop_reviews,
    serialize_review,
)


router = APIRouter(tags=["reviews"])


@router.post("/requests/{request_id}/review", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_request_review(
    request_id: uuid.UUID,
    payload: ReviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReviewResponse:
    try:
        request = await get_reviewable_request(db, request_id=request_id, user_id=current_user.id)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if detail == "Request not found" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc

    review = await create_review(
        db,
        request=request,
        user=current_user,
        rating=payload.rating,
        comment=payload.comment,
    )
    await db.commit()
    schedule_notification(dispatch_shop_new_review_notification(review.id))
    return serialize_review(review)


@router.get("/shops/{shop_id}/reviews", response_model=ReviewListResponse)
async def get_shop_reviews(
    shop_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> ReviewListResponse:
    reviews, total = await list_shop_reviews(
        db,
        shop_id=shop_id,
        limit=limit,
        offset=offset,
    )
    return ReviewListResponse(
        items=[serialize_review(review) for review in reviews],
        total=total,
    )
