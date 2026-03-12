import pytest

from app.models.product import Product
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.transaction import Transaction
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_payment_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="payment-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Payment User",
    )
    shop = Shop(
        owner_email="payment-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Negozio Pagamenti",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Libro da prenotare",
        price_cents=1590,
    )
    db_session.add(product)
    await db_session.commit()
    return user, shop, product


async def create_request_record(db_session, *, user: User, shop: Shop, product: Product) -> ProductRequest:
    request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="123456",
        response_deadline=product.created_at,
        status="pending",
    )
    db_session.add(request)
    await db_session.commit()
    return request


@pytest.mark.asyncio
async def test_create_request_returns_transaction_client_secret(client, db_session, monkeypatch):
    user, _shop, product = await seed_payment_scenario(db_session)
    token = create_access_token(user.id, "user")

    monkeypatch.setattr(
        "app.services.payments.ensure_stripe_configured",
        lambda: None,
    )
    monkeypatch.setattr(
        "app.services.payments.stripe.Customer.create",
        lambda **kwargs: {"id": "cus_test_123"},
    )
    monkeypatch.setattr(
        "app.services.payments.stripe.PaymentIntent.create",
        lambda **kwargs: {"id": "pi_test_123", "client_secret": "secret_test_123"},
    )

    response = await client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": str(product.id)},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["transaction"]["amount_cents"] == 100
    assert body["transaction"]["stripe_client_secret"] == "secret_test_123"

    transactions_response = await client.get(
        "/api/v1/transactions",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert transactions_response.status_code == 200
    assert transactions_response.json()["total"] == 1


@pytest.mark.asyncio
async def test_get_transaction_detail_is_user_scoped(client, db_session):
    user, shop, product = await seed_payment_scenario(db_session)
    other_user = User(
        email="other-payment-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Other User",
    )
    db_session.add(other_user)
    await db_session.flush()
    request = await create_request_record(db_session, user=user, shop=shop, product=product)
    transaction = Transaction(
        request_id=request.id,
        user_id=user.id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_test_scope",
        status="pending",
    )
    db_session.add(transaction)
    await db_session.commit()

    token = create_access_token(user.id, "user")
    other_token = create_access_token(other_user.id, "user")

    ok_response = await client.get(
        f"/api/v1/transactions/{transaction.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ok_response.status_code == 200

    forbidden_response = await client.get(
        f"/api/v1/transactions/{transaction.id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert forbidden_response.status_code == 404


@pytest.mark.asyncio
async def test_stripe_webhook_updates_transaction_statuses(client, db_session, monkeypatch):
    user, shop, product = await seed_payment_scenario(db_session)
    request = await create_request_record(db_session, user=user, shop=shop, product=product)
    transaction = Transaction(
        request_id=request.id,
        user_id=user.id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_webhook_123",
        status="pending",
    )
    db_session.add(transaction)
    await db_session.commit()

    succeeded_event = {
        "type": "payment_intent.succeeded",
        "data": {"object": {"id": "pi_webhook_123", "latest_charge": "ch_123"}},
    }
    refunded_event = {
        "type": "charge.refunded",
        "data": {"object": {"id": "ch_123"}},
    }
    events = [succeeded_event, refunded_event]

    monkeypatch.setattr(
        "app.api.webhooks.construct_webhook_event",
        lambda payload, signature: events.pop(0),
    )

    first_response = await client.post(
        "/api/v1/webhooks/stripe",
        content=b"{}",
        headers={"Stripe-Signature": "sig_test"},
    )
    assert first_response.status_code == 200

    await db_session.refresh(transaction)
    assert transaction.status == "captured"
    assert transaction.stripe_charge_id == "ch_123"

    second_response = await client.post(
        "/api/v1/webhooks/stripe",
        content=b"{}",
        headers={"Stripe-Signature": "sig_test"},
    )
    assert second_response.status_code == 200

    await db_session.refresh(transaction)
    assert transaction.status == "refunded"
    assert transaction.refunded_at is not None
