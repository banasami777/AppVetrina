from datetime import date

from pydantic import BaseModel


class ShopStatsResponse(BaseModel):
    total_requests: int
    total_confirmed: int
    total_completed: int
    pending_requests: int
    avg_response_minutes: float
    confirm_rate: float
    pickup_rate: float
    rating_avg: float
    rating_count: int


class ShopWeeklyStatsItem(BaseModel):
    week_start: date
    week_label: str
    request_count: int


class ShopTagDistributionItem(BaseModel):
    tag_slug: str
    tag_name: str
    request_count: int


class ShopTopProductItem(BaseModel):
    product_id: str
    product_name: str
    booking_count: int
    image_url: str | None = None


class ShopWeeklyStatsResponse(BaseModel):
    items: list[ShopWeeklyStatsItem]
    tag_distribution: list[ShopTagDistributionItem]
    top_products: list[ShopTopProductItem]
    zero_booking_products: list[ShopTopProductItem]
