import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.refresh_token import RefreshToken
from app.models.shop import Shop
from app.models.user import User
from app.schemas.auth import TokenResponse


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def create_access_token(subject_id: uuid.UUID, role: str) -> str:
    now = _utcnow()
    expires_at = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload = {
        "sub": str(subject_id),
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise ValueError("Invalid access token") from exc

    if payload.get("type") != "access":
        raise ValueError("Invalid token type")

    return payload


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def create_refresh_token(
    db: AsyncSession,
    subject_id: uuid.UUID,
    role: str,
) -> str:
    raw_token = secrets.token_urlsafe(48)
    refresh_token = RefreshToken(
        subject_id=subject_id,
        role=role,
        token_hash=hash_refresh_token(raw_token),
        expires_at=_utcnow() + timedelta(days=settings.jwt_refresh_token_expire_days),
    )
    db.add(refresh_token)
    await db.flush()
    return raw_token


async def build_token_response(
    db: AsyncSession,
    subject_id: uuid.UUID,
    role: str,
) -> TokenResponse:
    access_token = create_access_token(subject_id=subject_id, role=role)
    refresh_token = await create_refresh_token(db=db, subject_id=subject_id, role=role)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        role=role,
    )


async def authenticate_actor(
    db: AsyncSession,
    email: str,
    password: str,
) -> tuple[User | Shop, str] | None:
    normalized_email = email.lower().strip()

    user_result = await db.execute(select(User).where(User.email == normalized_email))
    user = user_result.scalar_one_or_none()

    shop_result = await db.execute(
        select(Shop).where(Shop.owner_email == normalized_email)
    )
    shop = shop_result.scalar_one_or_none()

    matches: list[tuple[User | Shop, str]] = []
    if user and verify_password(password, user.password_hash) and user.is_active:
        matches.append((user, "user"))
    if shop and verify_password(password, shop.password_hash) and shop.is_active:
        matches.append((shop, "shop"))

    if not matches:
        return None
    if len(matches) > 1:
        raise ValueError("Ambiguous credentials")
    return matches[0]


async def rotate_refresh_token(
    db: AsyncSession,
    raw_refresh_token: str,
) -> TokenResponse | None:
    token_hash = hash_refresh_token(raw_refresh_token)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    stored_token = result.scalar_one_or_none()
    if stored_token is None:
        return None
    if stored_token.revoked_at is not None or stored_token.expires_at <= _utcnow():
        return None

    stored_token.revoked_at = _utcnow()
    return await build_token_response(
        db=db,
        subject_id=stored_token.subject_id,
        role=stored_token.role,
    )


async def revoke_refresh_token(db: AsyncSession, raw_refresh_token: str) -> None:
    token_hash = hash_refresh_token(raw_refresh_token)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    stored_token = result.scalar_one_or_none()
    if stored_token and stored_token.revoked_at is None:
        stored_token.revoked_at = _utcnow()
