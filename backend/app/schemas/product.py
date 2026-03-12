import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.shop import ShopSummaryResponse
from app.schemas.tag import TagResponse


class ProductImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    image_url: str
    thumbnail_url: str
    sort_order: int


class ProductVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    variant_type: str
    price_cents_override: int | None
    is_available: bool
    sort_order: int


class ProductPreviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    price_cents: int
    is_available: bool
    image: ProductImageResponse | None = None


class ProductBasePayload(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    tag_id: uuid.UUID | None = None
    price_cents: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=5000)
    brand: str | None = Field(default=None, max_length=120)
    is_handmade: bool | None = None
    has_variants: bool | None = None
    isbn: str | None = Field(default=None, max_length=32)
    ean: str | None = Field(default=None, max_length=32)
    is_available: bool | None = None
    sort_order: int | None = Field(default=None, ge=0)


class ProductCreateRequest(ProductBasePayload):
    name: str = Field(min_length=1, max_length=200)
    tag_id: uuid.UUID
    price_cents: int = Field(gt=0)


class ProductUpdateRequest(ProductBasePayload):
    pass


class ProductVariantCreateRequest(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    variant_type: str = Field(min_length=1, max_length=20)
    price_cents_override: int | None = Field(default=None, gt=0)
    is_available: bool = True

    @field_validator("variant_type")
    @classmethod
    def validate_variant_type(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"size", "color", "other"}:
            raise ValueError("variant_type must be one of: size, color, other")
        return normalized


class ProductVariantUpdateRequest(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=120)
    variant_type: str | None = Field(default=None, min_length=1, max_length=20)
    price_cents_override: int | None = Field(default=None, gt=0)
    is_available: bool | None = None
    sort_order: int | None = Field(default=None, ge=0)

    @field_validator("variant_type")
    @classmethod
    def validate_variant_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if normalized not in {"size", "color", "other"}:
            raise ValueError("variant_type must be one of: size, color, other")
        return normalized


class ProductImageReorderRequest(BaseModel):
    image_ids: list[uuid.UUID] = Field(min_length=1)


class ProductListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    brand: str | None
    is_handmade: bool
    price_cents: int
    has_variants: bool
    is_available: bool
    image: ProductImageResponse | None = None
    shop: ShopSummaryResponse
    tag: TagResponse
    distance_meters: float | None = None


class ProductDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    brand: str | None
    is_handmade: bool
    price_cents: int
    has_variants: bool
    isbn: str | None
    ean: str | None
    is_available: bool
    view_count: int
    booking_count: int
    created_at: datetime
    updated_at: datetime
    images: list[ProductImageResponse]
    variants: list[ProductVariantResponse]
    shop: ShopSummaryResponse
    tag: TagResponse
    distance_meters: float | None = None


class ProductMerchantListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    brand: str | None
    is_handmade: bool
    price_cents: int
    has_variants: bool
    isbn: str | None
    ean: str | None
    is_available: bool
    is_active: bool
    sort_order: int
    view_count: int
    booking_count: int
    created_at: datetime
    updated_at: datetime
    tag: TagResponse
    images: list[ProductImageResponse]
    variants: list[ProductVariantResponse]


class ProductListResponse(BaseModel):
    items: list[ProductListItemResponse]
    total: int


class ProductMerchantListResponse(BaseModel):
    items: list[ProductMerchantListItemResponse]
    total: int


class PriceRangeResponse(BaseModel):
    min_eur: Decimal
    max_eur: Decimal
