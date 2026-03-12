import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.transaction import TransactionCreateResponse


REQUEST_STATUSES = (
    "pending",
    "confirmed",
    "declined",
    "expired",
    "picked_up",
    "cancelled",
    "no_show",
)


class RequestCreateRequest(BaseModel):
    product_id: uuid.UUID
    variant_id: uuid.UUID | None = None
    quantity: int = Field(default=1, ge=1, le=10)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class RequestVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    variant_type: str
    price_cents_override: int | None


class RequestProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    image_url: str | None = None
    price_cents: int


class RequestShopResponse(BaseModel):
    id: uuid.UUID
    shop_name: str
    address: str
    city: str | None = None
    phone: str | None = None


class RequestSummaryResponse(BaseModel):
    id: uuid.UUID
    status: str
    quantity: int
    notes: str | None
    has_review: bool = False
    pickup_code: str
    response_deadline: datetime
    pickup_deadline: datetime | None
    created_at: datetime
    product: RequestProductResponse
    shop: RequestShopResponse
    variant: RequestVariantResponse | None = None


class RequestDetailResponse(RequestSummaryResponse):
    decline_reason: str | None = None
    alternative_text: str | None = None
    responded_at: datetime | None = None
    picked_up_at: datetime | None = None
    response_time_minutes: float | None = None
    transaction: TransactionCreateResponse | None = None


class RequestListResponse(BaseModel):
    items: list[RequestSummaryResponse]
    total: int


class RequestStatusFilter(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in REQUEST_STATUSES:
            raise ValueError("Invalid request status")
        return normalized


class ShopRequestConfirmResponse(BaseModel):
    id: uuid.UUID
    status: str
    pickup_code: str
    pickup_deadline: datetime | None


class ShopRequestDeclineRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)
    alternative_text: str | None = Field(default=None, max_length=500)


class ShopRequestPickupRequest(BaseModel):
    pickup_code: str = Field(min_length=1, max_length=8)

    @field_validator("pickup_code")
    @classmethod
    def normalize_pickup_code(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Pickup code is required")
        return normalized


class ShopRequestPickupResponse(BaseModel):
    id: uuid.UUID
    status: str
    pickup_code: str
    picked_up_at: datetime
