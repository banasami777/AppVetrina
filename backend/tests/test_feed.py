import pytest

from app.models.product import Product, ProductImage
from app.models.shop import Shop
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


@pytest.mark.asyncio
async def test_feed_home_uses_profile_location_and_populates_sections(client, db_session):
    tags = await seed_tags(db_session)

    user = User(
        email="utente-feed@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Utente Feed",
        latitude=42.1032,
        longitude=12.1761,
    )
    near_shop = Shop(
        owner_email="shop-a@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria Centro",
        address="Via Roma 1, Bracciano",
        city="Bracciano",
        latitude=42.1030,
        longitude=12.1760,
        rating_avg=4.8,
        rating_count=12,
    )
    second_shop = Shop(
        owner_email="shop-b@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Ferramenta Lago",
        address="Via del Lago 2, Bracciano",
        city="Bracciano",
        latitude=42.1040,
        longitude=12.1770,
        rating_avg=4.4,
        rating_count=7,
    )
    db_session.add_all([user, near_shop, second_shop])
    await db_session.flush()
    await replace_shop_tags(db_session, near_shop.id, [tags[0].id])
    await replace_shop_tags(db_session, second_shop.id, [tags[3].id])

    top_product = Product(
        shop_id=near_shop.id,
        tag_id=tags[0].id,
        name="Romanzo illustrato",
        price_cents=1990,
        booking_count=8,
        view_count=20,
    )
    second_product = Product(
        shop_id=second_shop.id,
        tag_id=tags[3].id,
        name="Set cacciaviti",
        price_cents=2590,
        booking_count=4,
        view_count=11,
    )
    extra_same_tag = Product(
        shop_id=near_shop.id,
        tag_id=tags[0].id,
        name="Agenda 2026",
        price_cents=1490,
        booking_count=3,
        view_count=6,
    )
    db_session.add_all([top_product, second_product, extra_same_tag])
    await db_session.flush()
    db_session.add_all(
        [
            ProductImage(
                product_id=top_product.id,
                image_url="https://example.com/top.webp",
                thumbnail_url="https://example.com/top-thumb.webp",
                sort_order=0,
            ),
            ProductImage(
                product_id=second_product.id,
                image_url="https://example.com/second.webp",
                thumbnail_url="https://example.com/second-thumb.webp",
                sort_order=0,
            ),
        ]
    )
    await db_session.commit()

    token = create_access_token(user.id, "user")
    response = await client.get(
        "/api/v1/feed/home",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["per_te"][0]["name"] == "Romanzo illustrato"
    assert body["vicino_a_te"][0]["shop"]["shop_name"] == "Libreria Centro"
    assert body["per_categoria"][0]["tag_slug"] in {"libreria", "ferramenta"}
    assert body["negozi_evidenza"][0]["shop_name"] == "Libreria Centro"
    assert body["negozi_evidenza"][0]["product_count"] == 2


@pytest.mark.asyncio
async def test_feed_home_requires_location_when_missing_everywhere(client, db_session):
    user = User(
        email="utente-no-location@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Utente Senza Posizione",
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(user.id, "user")
    response = await client.get(
        "/api/v1/feed/home",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert "location" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_feed_by_tag_filters_with_distance(client, db_session):
    tags = await seed_tags(db_session)

    near_shop = Shop(
        owner_email="shop-near-tag@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria Piazza",
        address="Piazza 1, Bracciano",
        city="Bracciano",
        latitude=42.1030,
        longitude=12.1760,
    )
    far_shop = Shop(
        owner_email="shop-far-tag@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Libreria Fuori Mano",
        address="Periferia 9, Bracciano",
        city="Bracciano",
        latitude=42.1600,
        longitude=12.2800,
    )
    db_session.add_all([near_shop, far_shop])
    await db_session.flush()

    db_session.add_all(
        [
            Product(
                shop_id=near_shop.id,
                tag_id=tags[0].id,
                name="Libro vicino",
                price_cents=1200,
                booking_count=9,
            ),
            Product(
                shop_id=far_shop.id,
                tag_id=tags[0].id,
                name="Libro lontano",
                price_cents=1300,
                booking_count=15,
            ),
        ]
    )
    await db_session.commit()

    response = await client.get(
        f"/api/v1/feed/by-tag/{tags[0].slug}",
        params={"lat": 42.1032, "lng": 12.1762, "radius_km": 5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Libro vicino"
    assert body["items"][0]["shop"]["distance_km"] is not None


@pytest.mark.asyncio
async def test_feed_by_shop_alias_returns_public_products(client, db_session):
    tags = await seed_tags(db_session)

    shop = Shop(
        owner_email="shop-alias@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Emporio Bracciano",
        address="Via Napoli 3, Bracciano",
        city="Bracciano",
    )
    db_session.add(shop)
    await db_session.flush()

    visible_product = Product(
        shop_id=shop.id,
        tag_id=tags[10].id,
        name="Candela profumata",
        price_cents=990,
        booking_count=2,
    )
    hidden_product = Product(
        shop_id=shop.id,
        tag_id=tags[10].id,
        name="Prodotto nascosto",
        price_cents=890,
        is_active=False,
    )
    db_session.add_all([visible_product, hidden_product])
    await db_session.flush()
    db_session.add(
        ProductImage(
            product_id=visible_product.id,
            image_url="https://example.com/candela.webp",
            thumbnail_url="https://example.com/candela-thumb.webp",
            sort_order=0,
        )
    )
    await db_session.commit()

    response = await client.get(
        f"/api/v1/feed/by-shop/{shop.id}",
        params={"search": "Candela"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Candela profumata"
    assert body["items"][0]["images"][0]["image_url"] == "https://example.com/candela.webp"
