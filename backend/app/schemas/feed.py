import uuid

from pydantic import BaseModel

from app.schemas.tag import TagResponse


class FeedProductImageResponse(BaseModel):
    image_url: str


class FeedProductShopResponse(BaseModel):
    id: uuid.UUID
    shop_name: str
    distance_km: float | None = None


class FeedProductItemResponse(BaseModel):
    id: uuid.UUID
    name: str
    price_cents: int
    images: list[FeedProductImageResponse]
    shop: FeedProductShopResponse
    tag: TagResponse


class FeedSectionResponse(BaseModel):
    tag_slug: str
    tag_name: str
    products: list[FeedProductItemResponse]


class FeedProductListResponse(BaseModel):
    items: list[FeedProductItemResponse]
    total: int


class FeedShopItemResponse(BaseModel):
    id: uuid.UUID
    shop_name: str
    rating_avg: float
    product_count: int
    distance_km: float | None = None
    logo_url: str | None = None


class HomeFeedResponse(BaseModel):
    per_te: list[FeedProductItemResponse]
    vicino_a_te: list[FeedProductItemResponse]
    per_categoria: list[FeedSectionResponse]
    negozi_evidenza: list[FeedShopItemResponse]
