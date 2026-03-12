from sqlalchemy import Boolean, Float, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Shop(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "shops"

    owner_email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    shop_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    zip_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    opening_hours: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    avg_response_minutes: Mapped[float] = mapped_column(
        Float,
        default=0,
        server_default="0",
    )
    total_requests: Mapped[int] = mapped_column(default=0, server_default="0")
    total_confirmed: Mapped[int] = mapped_column(default=0, server_default="0")
    total_completed: Mapped[int] = mapped_column(default=0, server_default="0")
    rating_avg: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    rating_count: Mapped[int] = mapped_column(default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    fcm_token: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notification_email: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
    )
    notification_push: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
    )

    products = relationship(
        "Product",
        back_populates="shop",
        cascade="all, delete-orphan",
    )
