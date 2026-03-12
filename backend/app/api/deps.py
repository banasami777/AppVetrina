import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.shop import Shop
from app.models.user import User
from app.services.auth import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user_from_token(token: str, db: AsyncSession) -> User:
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise _unauthorized(str(exc)) from exc

    if payload.get("role") != "user":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a user")

    result = await db.execute(select(User).where(User.id == uuid.UUID(payload["sub"])))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise _unauthorized("User not found")
    return user


async def get_current_shop_from_token(token: str, db: AsyncSession) -> Shop:
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise _unauthorized(str(exc)) from exc

    if payload.get("role") != "shop":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a shop")

    result = await db.execute(select(Shop).where(Shop.id == uuid.UUID(payload["sub"])))
    shop = result.scalar_one_or_none()
    if shop is None or not shop.is_active:
        raise _unauthorized("Shop not found")
    return shop


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise _unauthorized()
    return await get_current_user_from_token(credentials.credentials, db)


async def get_current_shop(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Shop:
    if credentials is None:
        raise _unauthorized()
    return await get_current_shop_from_token(credentials.credentials, db)
