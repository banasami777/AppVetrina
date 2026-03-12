import asyncio

import pytest

from app.models.product import Product, ProductImage
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.transaction import Transaction
from app.models.user import User
from app.services.auth import hash_password
from app.services.notifications import (
    dispatch_shop_new_request_notification,
    notify_shop_new_request,
    send_email,
)
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_notification_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="notify-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Utente Notifiche",
    )
    shop = Shop(
        owner_email="notify-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Negozio Notifiche",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
        notification_email=True,
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto Email",
        price_cents=1990,
    )
    db_session.add(product)
    await db_session.flush()
    db_session.add(
        ProductImage(
            product_id=product.id,
            image_url="https://example.com/prodotto.webp",
            thumbnail_url="https://example.com/prodotto-thumb.webp",
            sort_order=0,
        )
    )
    request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        notes="Vorrei passare nel pomeriggio",
        pickup_code="112233",
        response_deadline=product.created_at,
        status="pending",
    )
    db_session.add(request)
    await db_session.commit()
    return user, shop, product, request


@pytest.mark.asyncio
async def test_send_email_uses_resend(client, db_session, monkeypatch):
    sent_payloads = []

    monkeypatch.setattr("app.services.notifications.settings.resend_api_key", "re_test")
    monkeypatch.setattr("app.services.notifications.settings.from_email", "noreply@test.local")
    monkeypatch.setattr(
        "app.services.notifications.resend.Emails.send",
        lambda payload: sent_payloads.append(payload) or {"id": "email_123"},
    )

    delivered = await send_email(
        to="cliente@example.com",
        subject="Test",
        html="<p>Hello</p>",
    )

    assert delivered is True
    assert sent_payloads[0]["to"] == "cliente@example.com"
    assert sent_payloads[0]["subject"] == "Test"


@pytest.mark.asyncio
async def test_dispatch_shop_new_request_notification_renders_template(db_session, monkeypatch):
    _user, _shop, _product, request = await seed_notification_scenario(db_session)
    sent_payloads = []

    monkeypatch.setattr("app.services.notifications.settings.resend_api_key", "re_test")
    monkeypatch.setattr("app.services.notifications.settings.from_email", "noreply@test.local")
    monkeypatch.setattr(
        "app.services.notifications.resend.Emails.send",
        lambda payload: sent_payloads.append(payload) or {"id": "email_456"},
    )

    delivered = await notify_shop_new_request(db_session, request.id)

    assert delivered is True
    assert "Nuova richiesta" in sent_payloads[0]["subject"]
    assert "Prodotto Email" in sent_payloads[0]["html"]
    assert "https://example.com/prodotto.webp" in sent_payloads[0]["html"]


@pytest.mark.asyncio
async def test_notification_failure_does_not_break_flow(client, db_session, monkeypatch):
    _user, _shop, _product, request = await seed_notification_scenario(db_session)
    transaction = Transaction(
        request_id=request.id,
        user_id=request.user_id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_notify_webhook",
        status="pending",
    )
    db_session.add(transaction)
    await db_session.commit()

    monkeypatch.setattr(
        "app.api.webhooks.construct_webhook_event",
        lambda payload, signature: {
            "type": "payment_intent.succeeded",
            "data": {"object": {"id": "pi_notify_webhook", "latest_charge": "ch_notify"}},
        },
    )

    async def failing_notification(_request_id):
        raise RuntimeError("mail failed")

    scheduled = []

    def safe_schedule(coroutine):
        scheduled.append(asyncio.create_task(coroutine))

    monkeypatch.setattr(
        "app.api.webhooks.dispatch_shop_new_request_notification",
        failing_notification,
    )
    monkeypatch.setattr("app.api.webhooks.schedule_notification", safe_schedule)

    response = await client.post(
        "/api/v1/webhooks/stripe",
        content=b"{}",
        headers={"Stripe-Signature": "sig_test"},
    )

    assert response.status_code == 200
    await asyncio.gather(*scheduled, return_exceptions=True)
    await db_session.refresh(transaction)
    assert transaction.status == "captured"
