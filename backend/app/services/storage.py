import io
import uuid
from dataclasses import dataclass

from PIL import Image
from supabase import Client, create_client

from app.config import get_settings


settings = get_settings()

ALLOWED_IMAGE_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


class StorageConfigurationError(RuntimeError):
    pass


@dataclass(slots=True)
class UploadedImage:
    image_url: str
    thumbnail_url: str


def _build_client() -> Client:
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise StorageConfigurationError("Supabase storage is not configured")
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def _resize_image(raw_bytes: bytes, *, max_dimension: int) -> bytes:
    image = Image.open(io.BytesIO(raw_bytes))
    image = image.convert("RGB")
    image.thumbnail((max_dimension, max_dimension))
    output = io.BytesIO()
    image.save(output, format="WEBP", quality=85, method=6)
    return output.getvalue()


def process_product_image(raw_bytes: bytes, content_type: str) -> tuple[bytes, bytes]:
    if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValueError("Only JPEG, PNG and WebP images are allowed")
    if len(raw_bytes) > settings.max_image_size_mb * 1024 * 1024:
        raise ValueError(f"Image exceeds {settings.max_image_size_mb} MB")
    return (
        _resize_image(raw_bytes, max_dimension=settings.image_max_dimension_px),
        _resize_image(raw_bytes, max_dimension=settings.thumbnail_dimension_px),
    )


async def upload_product_image(
    *,
    shop_id: uuid.UUID,
    product_id: uuid.UUID,
    raw_bytes: bytes,
    content_type: str,
) -> UploadedImage:
    image_bytes, thumbnail_bytes = process_product_image(raw_bytes, content_type)
    client = _build_client()

    image_name = f"{uuid.uuid4()}.webp"
    thumb_name = f"{uuid.uuid4()}_thumb.webp"
    base_path = f"{shop_id}/{product_id}"
    image_path = f"{base_path}/{image_name}"
    thumbnail_path = f"{base_path}/{thumb_name}"

    storage = client.storage.from_(settings.supabase_storage_bucket)
    storage.upload(
        image_path,
        image_bytes,
        file_options={"content-type": "image/webp", "upsert": "false"},
    )
    storage.upload(
        thumbnail_path,
        thumbnail_bytes,
        file_options={"content-type": "image/webp", "upsert": "false"},
    )

    return UploadedImage(
        image_url=storage.get_public_url(image_path),
        thumbnail_url=storage.get_public_url(thumbnail_path),
    )


async def delete_public_file(file_url: str) -> None:
    if not settings.supabase_url:
        return
    marker = f"/storage/v1/object/public/{settings.supabase_storage_bucket}/"
    if marker not in file_url:
        return
    relative_path = file_url.split(marker, maxsplit=1)[1]
    client = _build_client()
    client.storage.from_(settings.supabase_storage_bucket).remove([relative_path])
