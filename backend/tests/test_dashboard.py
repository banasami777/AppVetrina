from datetime import timedelta

import pytest

from app.models.product import Product, ProductImage
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.requests import utcnow
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


@pytest.mark.asyncio
async def test_shop_stats_endpoints_return_metrics_and_weekly_series(client, db_session):
    tags = await seed_tags(db_session)

    shop = Shop(
        owner_email="stats@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Stats Shop",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
        total_requests=3,
        total_confirmed=2,
        total_completed=1,
        avg_response_minutes=22.5,
        rating_avg=4.5,
        rating_count=2,
    )
    user = User(
        email="stats-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Stats User",
    )
    db_session.add_all([shop, user])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto stats",
        price_cents=1200,
        booking_count=4,
    )
    zero_booking_product = Product(
        shop_id=shop.id,
        tag_id=tags[1].id,
        name="Prodotto fermo",
        price_cents=900,
        booking_count=0,
    )
    db_session.add_all([product, zero_booking_product])
    await db_session.flush()
    db_session.add_all(
        [
            ProductImage(
                product_id=product.id,
                image_url="https://example.com/top.webp",
                thumbnail_url="https://example.com/top-thumb.webp",
                sort_order=0,
            ),
            ProductImage(
                product_id=zero_booking_product.id,
                image_url="https://example.com/zero.webp",
                thumbnail_url="https://example.com/zero-thumb.webp",
                sort_order=0,
            ),
        ]
    )

    recent_pending = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        variant_id=None,
        tag_id=tags[0].id,
        quantity=1,
        pickup_code="111111",
        response_deadline=utcnow() + timedelta(minutes=30),
        status="pending",
        created_at=utcnow() - timedelta(days=2),
    )
    older_confirmed = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        variant_id=None,
        tag_id=tags[0].id,
        quantity=1,
        pickup_code="222222",
        response_deadline=utcnow() - timedelta(days=6),
        status="confirmed",
        created_at=utcnow() - timedelta(days=9),
    )
    oldest_picked_up = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        variant_id=None,
        tag_id=tags[0].id,
        quantity=1,
        pickup_code="333333",
        response_deadline=utcnow() - timedelta(days=20),
        status="picked_up",
        created_at=utcnow() - timedelta(days=16),
    )
    db_session.add_all([recent_pending, older_confirmed, oldest_picked_up])
    await db_session.commit()

    token = create_access_token(shop.id, "shop")
    headers = {"Authorization": f"Bearer {token}"}

    stats_response = await client.get("/api/v1/shops/me/stats", headers=headers)
    weekly_response = await client.get("/api/v1/shops/me/stats/weekly", headers=headers)

    assert stats_response.status_code == 200
    stats_body = stats_response.json()
    assert stats_body["total_requests"] == 3
    assert stats_body["pending_requests"] == 1
    assert stats_body["confirm_rate"] == pytest.approx(66.67, abs=0.01)
    assert stats_body["pickup_rate"] == 50.0

    assert weekly_response.status_code == 200
    weekly_body = weekly_response.json()
    assert len(weekly_body["items"]) == 8
    assert sum(item["request_count"] for item in weekly_body["items"]) == 3
    assert weekly_body["tag_distribution"][0]["tag_slug"] == tags[0].slug
    assert weekly_body["top_products"][0]["product_name"] == "Prodotto stats"
    assert weekly_body["top_products"][0]["booking_count"] == 4
    assert weekly_body["zero_booking_products"][0]["product_name"] == "Prodotto fermo"
