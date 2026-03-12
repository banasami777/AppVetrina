import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.tag import TagResponse


class ShopProductPreviewResponse(BaseModel):
    id: uuid.UUID
    name: str
    price_cents: int
    is_available: bool
    image_url: str | None = None


class ShopRegisterTagAssignment(BaseModel):
    tag_ids: list[uuid.UUID] = Field(default_factory=list)


class ShopSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    shop_name: str
    description: str | None
    address: str
    city: str | None
    zip_code: str | None
    logo_url: str | None
    avg_response_minutes: float
    rating_avg: float
    rating_count: int
    is_verified: bool
    product_count: int = 0
    distance_meters: float | None = None
    tags: list[TagResponse]


class ShopDetailResponse(ShopSummaryResponse):
    latitude: float | None
    longitude: float | None
    phone: str | None
    opening_hours: dict | None
    total_requests: int
    total_confirmed: int
    total_completed: int
    latest_products: list[ShopProductPreviewResponse] = Field(default_factory=list)


class ShopMeResponse(ShopDetailResponse):
    owner_email: EmailStr
    fcm_token: str | None
    notification_email: bool
    notification_push: bool
    is_active: bool


class ShopUpdateRequest(BaseModel):
    description: str | None = Field(default=None, max_length=2000)
    address: str | None = Field(default=None, min_length=5, max_length=300)
    city: str | None = Field(default=None, max_length=100)
    zip_code: str | None = Field(default=None, max_length=10)
    latitude: float | None = None
    longitude: float | None = None
    phone: str | None = Field(default=None, max_length=20)
    logo_url: str | None = Field(default=None, max_length=500)
    opening_hours: dict | None = None
    fcm_token: str | None = Field(default=None, max_length=500)
    notification_email: bool | None = None
    notification_push: bool | None = None
    tag_ids: list[uuid.UUID] | None = None
