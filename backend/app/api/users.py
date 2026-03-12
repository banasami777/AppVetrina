from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserLocationUpdateRequest, UserMeResponse, UserUpdateRequest


router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMeResponse)
async def get_my_user_profile(
    current_user: User = Depends(get_current_user),
) -> UserMeResponse:
    return UserMeResponse.model_validate(current_user)


@router.patch("/me", response_model=UserMeResponse)
async def update_my_user_profile(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    for field_name, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field_name, value)

    await db.commit()
    await db.refresh(current_user)
    return UserMeResponse.model_validate(current_user)


@router.patch("/me/location", response_model=UserMeResponse)
async def update_my_location(
    payload: UserLocationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    current_user.latitude = payload.latitude
    current_user.longitude = payload.longitude

    await db.commit()
    await db.refresh(current_user)
    return UserMeResponse.model_validate(current_user)
