import io

import pytest
from PIL import Image

from app.models.product import Product, ProductImage
from app.models.shop import Shop
from app.services.auth import hash_password
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


def build_test_image_bytes() -> bytes:
    image = Image.new("RGB", (800, 600), color=(20, 120, 200))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


async def register_shop_with_token(client) -> tuple[str, dict]:
    response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "merchant@example.com",
            "password": "supersecret123",
            "shop_name": "Merceria Lago",
            "address": "Via Roma 10, Bracciano",
            "latitude": 42.1030,
            "longitude": 12.1760,
        },
    )
    assert response.status_code == 201
    body = response.json()
    return body["access_token"], body


@pytest.mark.asyncio
async def test_shop_product_crud_and_variants_flow(client, db_session):
    tags = await seed_tags(db_session)
    await db_session.commit()
    access_token, _ = await register_shop_with_token(client)
    headers = {"Authorization": f"Bearer {access_token}"}

    create_response = await client.post(
        "/api/v1/shops/me/products",
        headers=headers,
        json={
            "name": "Diario scuola",
            "tag_id": str(tags[0].id),
            "price_cents": 1290,
            "description": "Copertina rigida",
            "brand": "Fabriano",
            "is_handmade": False,
        },
    )

    assert create_response.status_code == 201
    product = create_response.json()
    product_id = product["id"]
    assert product["shop"]["shop_name"] == "Merceria Lago"
    assert product["tag"]["slug"] == "libreria"

    variant_response = await client.post(
        f"/api/v1/shops/me/products/{product_id}/variants",
        headers=headers,
        json={
            "label": "A4",
            "variant_type": "size",
            "price_cents_override": 1490,
        },
    )
    assert variant_response.status_code == 201
    variant_id = variant_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/shops/me/products/{product_id}",
        headers=headers,
        json={
            "brand": "Fabriano Kids",
            "is_available": False,
            "sort_order": 3,
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["brand"] == "Fabriano Kids"
    assert update_response.json()["is_available"] is False

    detail_response = await client.get(
        f"/api/v1/shops/me/products/{product_id}",
        headers=headers,
    )
    assert detail_response.status_code == 200
    body = detail_response.json()
    assert body["variants"][0]["id"] == variant_id
    assert body["shop"]["product_count"] == 1

    list_response = await client.get("/api/v1/shops/me/products", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert list_response.json()["items"][0]["sort_order"] == 3

    delete_variant_response = await client.delete(
        f"/api/v1/shops/me/products/{product_id}/variants/{variant_id}",
        headers=headers,
    )
    assert delete_variant_response.status_code == 204

    delete_product_response = await client.delete(
        f"/api/v1/shops/me/products/{product_id}",
        headers=headers,
    )
    assert delete_product_response.status_code == 204

    post_delete_list = await client.get("/api/v1/shops/me/products", headers=headers)
    assert post_delete_list.status_code == 200
    assert post_delete_list.json()["items"][0]["is_active"] is False


@pytest.mark.asyncio
async def test_product_image_upload_reorder_and_delete(client, db_session, monkeypatch):
    tags = await seed_tags(db_session)
    await db_session.commit()
    access_token, _ = await register_shop_with_token(client)
    headers = {"Authorization": f"Bearer {access_token}"}

    create_product = await client.post(
        "/api/v1/shops/me/products",
        headers=headers,
        json={
            "name": "Album fotografico",
            "tag_id": str(tags[0].id),
            "price_cents": 2590,
        },
    )
    product_id = create_product.json()["id"]

    uploaded_urls: list[str] = []

    async def fake_upload_product_image(**kwargs):
        index = len(uploaded_urls) + 1
        image_url = f"https://cdn.example.com/image-{index}.webp"
        thumb_url = f"https://cdn.example.com/image-{index}-thumb.webp"
        uploaded_urls.extend([image_url, thumb_url])
        return type(
            "UploadedImage",
            (),
            {"image_url": image_url, "thumbnail_url": thumb_url},
        )()

    async def fake_delete_public_file(_file_url: str) -> None:
        return None

    monkeypatch.setattr("app.api.products.upload_product_image", fake_upload_product_image)
    monkeypatch.setattr("app.api.products.delete_public_file", fake_delete_public_file)

    file_bytes = build_test_image_bytes()
    upload_one = await client.post(
        f"/api/v1/shops/me/products/{product_id}/images",
        headers=headers,
        files={"file": ("photo.png", file_bytes, "image/png")},
    )
    upload_two = await client.post(
        f"/api/v1/shops/me/products/{product_id}/images",
        headers=headers,
        files={"file": ("photo2.png", file_bytes, "image/png")},
    )

    assert upload_one.status_code == 201
    assert upload_two.status_code == 201
    first_image_id = upload_one.json()["id"]
    second_image_id = upload_two.json()["id"]

    reorder_response = await client.patch(
        f"/api/v1/shops/me/products/{product_id}/images/reorder",
        headers=headers,
        json={"image_ids": [second_image_id, first_image_id]},
    )
    assert reorder_response.status_code == 200
    assert reorder_response.json()[0]["id"] == second_image_id
    assert reorder_response.json()[0]["sort_order"] == 0

    delete_response = await client.delete(
        f"/api/v1/shops/me/products/{product_id}/images/{first_image_id}",
        headers=headers,
    )
    assert delete_response.status_code == 204

    detail_response = await client.get(
        f"/api/v1/shops/me/products/{product_id}",
        headers=headers,
    )
    assert detail_response.status_code == 200
    assert len(detail_response.json()["images"]) == 1


@pytest.mark.asyncio
async def test_public_products_search_distance_and_detail_increment_view_count(client, db_session):
    tags = await seed_tags(db_session)

    near_shop = Shop(
        owner_email="shop-near@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria Centro",
        address="Via Roma 1, Bracciano",
        city="Bracciano",
        latitude=42.1030,
        longitude=12.1760,
    )
    far_shop = Shop(
        owner_email="shop-far@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria Colline",
        address="Via Colline 9, Bracciano",
        city="Bracciano",
        latitude=42.1400,
        longitude=12.2400,
    )
    db_session.add_all([near_shop, far_shop])
    await db_session.flush()
    await replace_shop_tags(db_session, near_shop.id, [tags[0].id])
    await replace_shop_tags(db_session, far_shop.id, [tags[0].id])

    near_product = Product(
        shop_id=near_shop.id,
        tag_id=tags[0].id,
        name="Romanzo storico",
        description="Edizione illustrata",
        brand="Mondadori",
        price_cents=1890,
        booking_count=5,
    )
    far_product = Product(
        shop_id=far_shop.id,
        tag_id=tags[0].id,
        name="Romanzo fantasy",
        description="Copertina rigida",
        brand="Feltrinelli",
        price_cents=2090,
        booking_count=1,
    )
    hidden_product = Product(
        shop_id=near_shop.id,
        tag_id=tags[0].id,
        name="Prodotto nascosto",
        price_cents=999,
        is_active=False,
    )
    db_session.add_all([near_product, far_product, hidden_product])
    await db_session.flush()
    db_session.add(
        ProductImage(
            product_id=near_product.id,
            image_url="https://example.com/near.webp",
            thumbnail_url="https://example.com/near-thumb.webp",
            sort_order=0,
        )
    )
    await db_session.commit()

    list_response = await client.get(
        "/api/v1/products",
        params={
            "tag": "libreria",
            "search": "Romanzo",
            "lat": 42.1032,
            "lng": 12.1762,
            "sort_by": "distance",
        },
    )
    assert list_response.status_code == 200
    body = list_response.json()
    assert body["total"] == 2
    assert body["items"][0]["name"] == "Romanzo storico"
    assert body["items"][0]["distance_meters"] <= body["items"][1]["distance_meters"]
    assert body["items"][0]["shop"]["product_count"] == 1

    detail_response = await client.get(
        f"/api/v1/products/{near_product.id}",
        params={"lat": 42.1032, "lng": 12.1762},
    )
    assert detail_response.status_code == 200
    detail_body = detail_response.json()
    assert detail_body["view_count"] == 1
    assert detail_body["images"][0]["image_url"] == "https://example.com/near.webp"
    assert detail_body["shop"]["product_count"] == 1

    storefront_response = await client.get(f"/api/v1/shops/{near_shop.id}/products")
    assert storefront_response.status_code == 200
    assert storefront_response.json()["total"] == 1
    assert storefront_response.json()["items"][0]["name"] == "Romanzo storico"
