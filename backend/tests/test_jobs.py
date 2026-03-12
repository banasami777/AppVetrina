from datetime import timedelta

import pytest

from app.models.product import Product
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.transaction import Transaction
from app.models.user import User
from app.services.auth import hash_password
from app.services.jobs.expire_no_show import expire_no_show_requests
from app.services.jobs.expire_requests import expire_pending_requests
from app.services.jobs.send_reminders import send_pickup_reminders
from app.services.jobs.update_metrics import refresh_shop_metrics
from app.services.requests import utcnow
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_jobs_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="jobs-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="User Jobs",
    )
    shop = Shop(
        owner_email="jobs-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Jobs Shop",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])
    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Prodotto jobs",
        price_cents=1990,
    )
    db_session.add(product)
    await db_session.flush()

    expired_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="111111",
        response_deadline=utcnow() - timedelta(minutes=5),
        status="pending",
    )
    no_show_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="222222",
        response_deadline=utcnow() - timedelta(days=2),
        pickup_deadline=utcnow() - timedelta(minutes=5),
        responded_at=utcnow() - timedelta(days=2),
        response_time_minutes=12,
        status="confirmed",
    )
    reminder_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="333333",
        response_deadline=utcnow() - timedelta(hours=1),
        pickup_deadline=utcnow() + timedelta(hours=3),
        responded_at=utcnow() - timedelta(hours=2),
        response_time_minutes=25,
        status="confirmed",
        reminder_sent=False,
    )
    metric_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="444444",
        response_deadline=utcnow() - timedelta(days=1),
        pickup_deadline=utcnow() + timedelta(days=1),
        responded_at=utcnow() - timedelta(hours=12),
        response_time_minutes=8,
        status="confirmed",
    )
    db_session.add_all([expired_request, no_show_request, reminder_request, metric_request])
    await db_session.flush()

    expired_tx = Transaction(
        request_id=expired_request.id,
        user_id=user.id,
        amount_cents=100,
        currency="eur",
        stripe_payment_intent_id="pi_expired",
        stripe_charge_id="ch_expired",
        status="captured",
    )
    db_session.add(expired_tx)
    await db_session.commit()
    return shop, expired_request, no_show_request, reminder_request, metric_request, expired_tx


@pytest.mark.asyncio
async def test_expire_pending_requests_refunds_and_notifies(db_session, session_maker, monkeypatch):
    _shop, expired_request, _no_show_request, _reminder_request, _metric_request, expired_tx = await seed_jobs_scenario(
        db_session
    )
    refunded = []
    notified = []

    async def fake_refund(session, tx):
        refunded.append(tx.id)
        tx.status = "refunded"
        return tx

    async def fake_notify(request_id):
        notified.append(request_id)
        return True

    monkeypatch.setattr("app.services.jobs.expire_requests.refund_transaction", fake_refund)
    monkeypatch.setattr("app.services.jobs.expire_requests.dispatch_user_expired_notification", fake_notify)

    processed = await expire_pending_requests(session_maker)

    assert processed == 1
    await db_session.refresh(expired_request)
    await db_session.refresh(expired_tx)
    assert expired_request.status == "expired"
    assert expired_request.responded_at is not None
    assert refunded == [expired_tx.id]
    assert notified == [expired_request.id]


@pytest.mark.asyncio
async def test_expire_no_show_is_idempotent(db_session, session_maker):
    _shop, _expired_request, no_show_request, _reminder_request, _metric_request, _expired_tx = await seed_jobs_scenario(
        db_session
    )

    processed_first = await expire_no_show_requests(session_maker)
    processed_second = await expire_no_show_requests(session_maker)

    await db_session.refresh(no_show_request)
    assert processed_first == 1
    assert processed_second == 0
    assert no_show_request.status == "no_show"


@pytest.mark.asyncio
async def test_send_pickup_reminders_marks_request_once(db_session, session_maker, monkeypatch):
    _shop, _expired_request, _no_show_request, reminder_request, _metric_request, _expired_tx = await seed_jobs_scenario(
        db_session
    )
    reminded = []

    async def fake_notify(request_id):
        reminded.append(request_id)
        return True

    monkeypatch.setattr("app.services.jobs.send_reminders.dispatch_user_pickup_reminder_notification", fake_notify)

    processed_first = await send_pickup_reminders(session_maker)
    processed_second = await send_pickup_reminders(session_maker)

    await db_session.refresh(reminder_request)
    assert processed_first == 1
    assert processed_second == 0
    assert reminder_request.reminder_sent is True
    assert reminded == [reminder_request.id]


@pytest.mark.asyncio
async def test_refresh_shop_metrics_recomputes_average(db_session, session_maker):
    shop, _expired_request, _no_show_request, _reminder_request, _metric_request, _expired_tx = await seed_jobs_scenario(
        db_session
    )
    shop.avg_response_minutes = 0
    shop.total_confirmed = 0
    await db_session.commit()

    processed = await refresh_shop_metrics(session_maker)

    await db_session.refresh(shop)
    assert processed == 1
    assert shop.total_confirmed == 3
    assert shop.avg_response_minutes > 0
