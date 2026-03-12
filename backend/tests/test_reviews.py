from datetime import timedelta

import pytest

from app.models.product import Product
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.requests import utcnow
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_review_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="review-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Mario Rossi",
    )
    shop = Shop(
        owner_email="review-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Review Shop",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto review",
        price_cents=1990,
    )
    db_session.add(product)
    await db_session.flush()
    request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="445566",
        response_deadline=utcnow() - timedelta(days=2),
        pickup_deadline=utcnow() - timedelta(days=1),
        responded_at=utcnow() - timedelta(days=2, hours=1),
        picked_up_at=utcnow() - timedelta(days=1),
        response_time_minutes=18.5,
        status="picked_up",
    )
    db_session.add(request)
    await db_session.commit()
    return user, shop, product, request


@pytest.mark.asyncio
async def test_user_can_create_review_and_updates_shop_metrics(client, db_session, monkeypatch):
    user, shop, _product, request = await seed_review_scenario(db_session)
    user_token = create_access_token(user.id, "user")
    scheduled = []
    notified = []

    async def fake_notify(review_id):
        notified.append(review_id)
        return True

    monkeypatch.setattr(
        "app.api.reviews.dispatch_shop_new_review_notification",
        fake_notify,
    )
    monkeypatch.setattr(
        "app.api.reviews.schedule_notification",
        lambda coroutine: scheduled.append(coroutine),
    )

    response = await client.post(
        f"/api/v1/requests/{request.id}/review",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"rating": 5, "comment": "<b>Ottimo</b> servizio"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["rating"] == 5
    assert body["comment"] == "Ottimo servizio"
    assert body["user_name"] == "Mario Rossi"

    for coroutine in scheduled:
        await coroutine

    await db_session.refresh(shop)
    assert shop.rating_count == 1
    assert shop.rating_avg == 5.0
    assert len(notified) == 1


@pytest.mark.asyncio
async def test_user_cannot_review_twice_or_after_window(client, db_session):
    user, shop, _product, request = await seed_review_scenario(db_session)
    user_token = create_access_token(user.id, "user")

    first_response = await client.post(
        f"/api/v1/requests/{request.id}/review",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"rating": 4, "comment": "Molto bene"},
    )
    assert first_response.status_code == 201

    duplicate_response = await client.post(
        f"/api/v1/requests/{request.id}/review",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"rating": 5, "comment": "Seconda review"},
    )
    assert duplicate_response.status_code == 400
    assert duplicate_response.json()["detail"] == "Review already exists for this request"

    late_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=request.product_id,
        tag_id=request.tag_id,
        quantity=1,
        pickup_code="778899",
        response_deadline=utcnow() - timedelta(days=20),
        pickup_deadline=utcnow() - timedelta(days=18),
        responded_at=utcnow() - timedelta(days=20),
        picked_up_at=utcnow() - timedelta(days=10),
        response_time_minutes=10,
        status="picked_up",
    )
    db_session.add(late_request)
    await db_session.commit()

    expired_window_response = await client.post(
        f"/api/v1/requests/{late_request.id}/review",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"rating": 3, "comment": "Troppo tardi"},
    )
    assert expired_window_response.status_code == 400
    assert expired_window_response.json()["detail"] == "Review window has expired"


@pytest.mark.asyncio
async def test_public_can_list_shop_reviews_without_email(client, db_session):
    user, shop, _product, request = await seed_review_scenario(db_session)
    user_token = create_access_token(user.id, "user")

    create_response = await client.post(
        f"/api/v1/requests/{request.id}/review",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"rating": 5, "comment": "Perfetto"},
    )
    assert create_response.status_code == 201

    list_response = await client.get(f"/api/v1/shops/{shop.id}/reviews")
    assert list_response.status_code == 200
    body = list_response.json()
    assert body["total"] == 1
    assert body["items"][0]["user_name"] == "Mario Rossi"
    assert "email" not in body["items"][0]
