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


async def seed_shop_response_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="shop-response-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="User Shop Response",
    )
    shop = Shop(
        owner_email="shop-response@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Shop Response",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto risposta",
        price_cents=1890,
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
        response_deadline=utcnow() + timedelta(minutes=30),
        status="pending",
    )
    db_session.add(request)
    await db_session.flush()
    transaction = Transaction(
        request_id=request.id,
        user_id=user.id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_shop_response",
        stripe_charge_id="ch_shop_response",
        status="captured",
    )
    db_session.add(transaction)
    await db_session.commit()
    return user, shop, product, request, transaction


@pytest.mark.asyncio
async def test_shop_can_confirm_request_and_updates_metrics(client, db_session, monkeypatch):
    _user, shop, _product, request, _transaction = await seed_shop_response_scenario(db_session)
    shop_token = create_access_token(shop.id, "shop")
    notified = []
    scheduled = []

    async def fake_notify(request_id):
        notified.append(request_id)
        return True

    monkeypatch.setattr(
        "app.api.shop_requests.dispatch_user_confirmed_notification",
        fake_notify,
    )
    monkeypatch.setattr(
        "app.api.shop_requests.schedule_notification",
        lambda coroutine: scheduled.append(coroutine),
    )

    response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/confirm",
        headers={"Authorization": f"Bearer {shop_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "confirmed"
    assert body["pickup_code"] == "445566"
    assert body["pickup_deadline"] is not None

    for coroutine in scheduled:
        await coroutine

    await db_session.refresh(request)
    await db_session.refresh(shop)
    assert request.status == "confirmed"
    assert request.responded_at is not None
    assert request.response_time_minutes is not None
    assert shop.total_confirmed == 1
    assert notified == [request.id]


@pytest.mark.asyncio
async def test_shop_can_decline_request_and_schedule_refund(client, db_session, monkeypatch):
    _user, shop, _product, request, transaction = await seed_shop_response_scenario(db_session)
    shop_token = create_access_token(shop.id, "shop")
    refunded_ids = []
    notified = []

    async def fake_refund(_session, tx):
        refunded_ids.append(tx.id)
        tx.status = "refunded"
        return tx

    async def fake_notify(request_id):
        notified.append(request_id)
        return True

    scheduled = []

    def inline_schedule(coroutine):
        scheduled.append(coroutine)

    @asynccontextmanager
    async def fake_get_db_session():
        yield db_session

    monkeypatch.setattr("app.api.shop_requests.refund_transaction", fake_refund)
    monkeypatch.setattr("app.api.shop_requests.dispatch_user_declined_notification", fake_notify)
    monkeypatch.setattr("app.api.shop_requests.schedule_notification", inline_schedule)
    monkeypatch.setattr("app.api.shop_requests.get_db_session", fake_get_db_session)

    response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/decline",
        headers={"Authorization": f"Bearer {shop_token}"},
        json={"reason": "Prodotto esaurito", "alternative_text": "Disponibile domani"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "declined"

    for coroutine in scheduled:
        await coroutine

    await db_session.refresh(request)
    await db_session.refresh(transaction)
    assert request.status == "declined"
    assert request.decline_reason == "Prodotto esaurito"
    assert refunded_ids == [transaction.id]
    assert notified == [request.id]


@pytest.mark.asyncio
async def test_shop_cannot_respond_to_expired_or_foreign_request(client, db_session):
    _user, shop, _product, request, _transaction = await seed_shop_response_scenario(db_session)
    other_shop = Shop(
        owner_email="other-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Other Shop",
        address="Via Test 1, Bracciano",
    )
    db_session.add(other_shop)
    await db_session.commit()

    request.response_deadline = utcnow() - timedelta(minutes=1)
    await db_session.commit()

    shop_token = create_access_token(shop.id, "shop")
    other_shop_token = create_access_token(other_shop.id, "shop")

    expired_response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/confirm",
        headers={"Authorization": f"Bearer {shop_token}"},
    )
    assert expired_response.status_code == 400

    foreign_response = await client.post(
        f"/api/v1/shops/me/requests/{request.id}/decline",
        headers={"Authorization": f"Bearer {other_shop_token}"},
        json={"reason": "Nope"},
    )
    assert foreign_response.status_code == 404
