from contextlib import asynccontextmanager
from datetime import timedelta

import pytest

from app.models.product import Product
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.transaction import Transaction
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.requests import utcnow
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_pickup_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="pickup-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="User Pickup",
    )
    shop = Shop(
        owner_email="pickup-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Pickup Shop",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto ritiro",
        price_cents=2590,
    )
    db_session.add(product)
    await db_session.flush()
    request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="AB12CD",
        response_deadline=utcnow() - timedelta(hours=2),
        pickup_deadline=utcnow() - timedelta(hours=1),
        responded_at=utcnow() - timedelta(hours=3),
        response_time_minutes=12.5,
        status="confirmed",
    )
    db_session.add(request)
    await db_session.flush()
    transaction = Transaction(
        request_id=request.id,
        user_id=user.id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_pickup",
        stripe_charge_id="ch_pickup",
        status="captured",
    )
    db_session.add(transaction)
    await db_session.commit()
    return user, shop, product, request, transaction


@pytest.mark.asyncio
async def test_shop_can_mark_pickup_case_insensitive_and_refund(client, db_session, monkeypatch):
    _user, shop, _product, request, transaction = await seed_pickup_scenario(db_session)
    shop_token = create_access_token(shop.id, "shop")
    refunded_ids = []
    scheduled = []

    async def fake_refund(_session, tx):
        refunded_ids.append(tx.id)
        tx.status = "refunded"
        return tx

    @asynccontextmanager
    async def fake_get_db_session():
        yield db_session

    monkeypatch.setattr("app.api.shop_requests.refund_transaction", fake_refund)
    monkeypatch.setattr("app.api.shop_requests.schedule_notification", lambda coroutine: scheduled.append(coroutine))
    monkeypatch.setattr("app.api.shop_requests.get_db_session", fake_get_db_session)

    response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/pickup",
        headers={"Authorization": f"Bearer {shop_token}"},
        json={"pickup_code": "ab12cd"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "picked_up"
    assert body["pickup_code"] == "AB12CD"
    assert body["picked_up_at"] is not None

    for coroutine in scheduled:
        await coroutine

    await db_session.refresh(request)
    await db_session.refresh(shop)
    await db_session.refresh(transaction)
    assert request.status == "picked_up"
    assert request.picked_up_at is not None
    assert shop.total_completed == 1
    assert refunded_ids == [transaction.id]


@pytest.mark.asyncio
async def test_shop_cannot_pickup_with_wrong_code(client, db_session):
    _user, shop, _product, request, _transaction = await seed_pickup_scenario(db_session)
    shop_token = create_access_token(shop.id, "shop")

    response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/pickup",
        headers={"Authorization": f"Bearer {shop_token}"},
        json={"pickup_code": "wrong"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid pickup code"


@pytest.mark.asyncio
async def test_shop_cannot_pickup_non_confirmed_or_foreign_request(client, db_session):
    _user, shop, _product, request, _transaction = await seed_pickup_scenario(db_session)
    other_shop = Shop(
        owner_email="pickup-other-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Other Pickup Shop",
        address="Via Test 1, Bracciano",
    )
    db_session.add(other_shop)
    await db_session.commit()

    request.status = "declined"
    await db_session.commit()

    shop_token = create_access_token(shop.id, "shop")
    other_shop_token = create_access_token(other_shop.id, "shop")

    invalid_status_response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/pickup",
        headers={"Authorization": f"Bearer {shop_token}"},
        json={"pickup_code": "AB12CD"},
    )
    assert invalid_status_response.status_code == 400
    assert invalid_status_response.json()["detail"] == "Request is not confirmed"

    foreign_response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/pickup",
        headers={"Authorization": f"Bearer {other_shop_token}"},
        json={"pickup_code": "AB12CD"},
    )
    assert foreign_response.status_code == 404
