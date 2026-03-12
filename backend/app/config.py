from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Prenota Locale API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = True
    api_v1_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:5173"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:4173",
            "http://localhost:5173",
        ]
    )

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/prenota_locale"
    )
    alembic_database_url: str | None = None

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    stripe_secret_key: str = ""
    stripe_publishable_key: str = ""
    stripe_webhook_secret: str = ""
    deposit_amount_cents: int = 100

    resend_api_key: str = ""
    from_email: str = "noreply@example.com"

    firebase_credentials_json: str = ""

    google_maps_api_key: str = ""

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "product-images"

    max_image_size_mb: int = 5
    max_images_per_product: int = 5
    image_max_dimension_px: int = 1200
    thumbnail_dimension_px: int = 300

    default_search_radius_km: int = 10
    request_response_timeout_minutes: int = 60
    pickup_deadline_hours: int = 48
    max_active_requests_per_user: int = 5
    feed_radius_km: int = 5
    feed_max_items_per_section: int = 20
    feed_max_tag_sections: int = 3
    review_window_days: int = 7


@lru_cache
def get_settings() -> Settings:
    return Settings()
