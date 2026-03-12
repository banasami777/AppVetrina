import io

import pytest
from PIL import Image

from app.models.product import Product, ProductImage
from app.models.shop import Shop
from app.services.auth import hash_password
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


@pytest.mark.asyncio
async def test_register_shop_can_assign_tags_and_get_me(client, db_session):
    tags = await seed_tags(db_session)
    await db_session.commit()

    register_response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "negozio@example.com",
            "password": "supersecret123",
            "shop_name": "Cartoleria Lago",
            "address": "Via Roma 10, Bracciano",
            "tag_ids": [str(tags[0].id), str(tags[1].id)],
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.get(
        "/api/v1/shops/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["owner_email"] == "negozio@example.com"
    assert [tag["slug"] for tag in body["tags"]] == ["libreria", "farmacia"]


@pytest.mark.asyncio
async def test_patch_shops_me_updates_profile_and_tags(client, db_session):
    tags = await seed_tags(db_session)
    await db_session.commit()

    register_response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "bottega@example.com",
            "password": "supersecret123",
            "shop_name": "Bottega Centro",
            "address": "Piazza Mazzini 3, Bracciano",
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.patch(
        "/api/v1/shops/me",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "description": "Cartoleria indipendente nel centro storico",
            "city": "Bracciano",
            "zip_code": "00062",
            "phone": "+3906123456",
            "tag_ids": [str(tags[2].id), str(tags[3].id)],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "Cartoleria indipendente nel centro storico"
    assert body["city"] == "Bracciano"
    assert [tag["slug"] for tag in body["tags"]] == ["cancelleria", "ferramenta"]


@pytest.mark.asyncio
async def test_get_shops_filters_by_tag_and_search(client, db_session):
    tags = await seed_tags(db_session)

    first_shop = Shop(
        owner_email="shop1@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria del Lago",
        address="Via del Lago 1, Bracciano",
        city="Bracciano",
        description="Libri e narrativa",
    )
    second_shop = Shop(
        owner_email="shop2@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Ferramenta Centro",
        address="Corso Umberto 2, Bracciano",
        city="Bracciano",
        description="Utensili e fai da te",
    )
    db_session.add_all([first_shop, second_shop])
    await db_session.flush()
    await replace_shop_tags(db_session, first_shop.id, [tags[0].id])
    await replace_shop_tags(db_session, second_shop.id, [tags[3].id])
    await db_session.commit()

    response = await client.get("/api/v1/shops", params={"tag": "libreria", "search": "Lago"})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["shop_name"] == "Libreria del Lago"
    assert body[0]["tags"][0]["slug"] == "libreria"


@pytest.mark.asyncio
async def test_get_shops_filters_by_distance_and_sorts_nearest_first(client, db_session):
    tags = await seed_tags(db_session)

    near_shop = Shop(
        owner_email="near@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Negozio Vicino",
        address="Centro 1, Bracciano",
        city="Bracciano",
        latitude=42.1029,
        longitude=12.1756,
    )
    far_shop = Shop(
        owner_email="far@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Negozio Lontano",
        address="Centro 2, Bracciano",
        city="Bracciano",
        latitude=42.1529,
        longitude=12.2756,
    )
    db_session.add_all([near_shop, far_shop])
    await db_session.flush()
    await replace_shop_tags(db_session, near_shop.id, [tags[0].id])
    await replace_shop_tags(db_session, far_shop.id, [tags[0].id])
    await db_session.commit()

    response = await client.get(
        "/api/v1/shops",
        params={
            "tag": "libreria",
            "lat": 42.1034,
            "lng": 12.1762,
            "radius_km": 5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["shop_name"] == "Negozio Vicino"
    assert body[0]["distance_meters"] is not None


@pytest.mark.asyncio
async def test_get_shops_with_distance_returns_nearest_first_without_radius(client, db_session):
    tags = await seed_tags(db_session)

    first_shop = Shop(
        owner_email="distance1@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Alfa",
        address="Via A, Bracciano",
        city="Bracciano",
        latitude=42.1030,
        longitude=12.1760,
    )
    second_shop = Shop(
        owner_email="distance2@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Beta",
        address="Via B, Bracciano",
        city="Bracciano",
        latitude=42.1200,
        longitude=12.1900,
    )
    db_session.add_all([first_shop, second_shop])
    await db_session.flush()
    await replace_shop_tags(db_session, first_shop.id, [tags[0].id])
    await replace_shop_tags(db_session, second_shop.id, [tags[0].id])
    await db_session.commit()

    response = await client.get(
        "/api/v1/shops",
        params={
            "tag": "libreria",
            "lat": 42.1034,
            "lng": 12.1762,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["shop_name"] == "Alfa"
    assert body[0]["distance_meters"] <= body[1]["distance_meters"]


@pytest.mark.asyncio
async def test_get_shop_detail_returns_tags(client, db_session):
    tags = await seed_tags(db_session)

    shop = Shop(
        owner_email="detail@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Emporio Bracciano",
        address="Via Principe di Napoli 4, Bracciano",
        city="Bracciano",
        phone="+3906987654",
    )
    db_session.add(shop)
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[4].id, tags[10].id])
    first_product = Product(
        shop_id=shop.id,
        tag_id=tags[4].id,
        name="Auricolari Bluetooth",
        price_cents=2990,
    )
    second_product = Product(
        shop_id=shop.id,
        tag_id=tags[10].id,
        name="Taccuino Premium",
        price_cents=1490,
    )
    db_session.add_all([first_product, second_product])
    await db_session.flush()
    db_session.add(
        ProductImage(
            product_id=first_product.id,
            image_url="https://example.com/product.webp",
            thumbnail_url="https://example.com/product-thumb.webp",
            sort_order=0,
        )
    )
    await db_session.commit()

    response = await client.get(f"/api/v1/shops/{shop.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["shop_name"] == "Emporio Bracciano"
    assert [tag["slug"] for tag in body["tags"]] == ["elettronica", "altro"]
    assert body["product_count"] == 2
    assert len(body["latest_products"]) == 2
    assert body["latest_products"][0]["image_url"] == "https://example.com/product.webp"
