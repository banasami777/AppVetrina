from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.shop import Shop
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    ShopRegisterRequest,
    TokenResponse,
    UserRegisterRequest,
)
from app.services.auth import (
    authenticate_actor,
    build_token_response,
    hash_password,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.services.geocoding import geocode_address
from app.services.shops import replace_shop_tags


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register/user", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.lower().strip()
    result = await db.execute(select(User).where(User.email == normalized_email))
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
    )
    db.add(user)
    await db.flush()
    token_response = await build_token_response(db=db, subject_id=user.id, role="user")
    await db.commit()
    return token_response


@router.post("/register/shop", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_shop(
    payload: ShopRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.lower().strip()
    result = await db.execute(select(Shop).where(Shop.owner_email == normalized_email))
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Shop with this email already exists",
        )

    latitude = payload.latitude
    longitude = payload.longitude
    if latitude is None and longitude is None:
        geocoded = await geocode_address(payload.address.strip())
        if geocoded is not None:
            latitude, longitude = geocoded

    shop = Shop(
        owner_email=normalized_email,
        password_hash=hash_password(payload.password),
        shop_name=payload.shop_name.strip(),
        address=payload.address.strip(),
        city=payload.city.strip() if payload.city else None,
        zip_code=payload.zip_code.strip() if payload.zip_code else None,
        phone=payload.phone.strip() if payload.phone else None,
        latitude=latitude,
        longitude=longitude,
    )
    db.add(shop)
    await db.flush()
    if payload.tag_ids:
        try:
            await replace_shop_tags(db, shop.id, payload.tag_ids)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
    token_response = await build_token_response(db=db, subject_id=shop.id, role="shop")
    await db.commit()
    return token_response


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    try:
        actor = await authenticate_actor(db=db, email=payload.email, password=payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    entity, role = actor
    token_response = await build_token_response(db=db, subject_id=entity.id, role=role)
    await db.commit()
    return token_response


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    payload: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    token_response = await rotate_refresh_token(db=db, raw_refresh_token=payload.refresh_token)
    if token_response is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    await db.commit()
    return token_response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutRequest,
    db: AsyncSession = Depends(get_db),
) -> Response:
    await revoke_refresh_token(db=db, raw_refresh_token=payload.refresh_token)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
