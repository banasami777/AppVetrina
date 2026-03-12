import pytest

from app.models.product import Product, ProductVariant
from app.models.request import ProductRequest
from app.models.shop import Shop
from app.models.user import User
from app.services.auth import create_access_token, hash_password
from app.services.shops import replace_shop_tags
from app.services.tag_seed import seed_tags


async def seed_request_scenario(db_session):
    tags = await seed_tags(db_session)
    user = User(
        email="request-user@example.com",
        password_hash=hash_password("supersecret123"),
        full_name="Request User",
    )
    shop = Shop(
        owner_email="request-shop@example.com",
        password_hash=hash_password("supersecret123"),
        shop_name="Cartoleria Richieste",
        address="Via Roma 10, Bracciano",
        city="Bracciano",
        phone="+3906123456",
    )
    db_session.add_all([user, shop])
    await db_session.flush()
    await replace_shop_tags(db_session, shop.id, [tags[0].id])

    product = Product(
        shop_id=shop.id,
        tag_id=tags[0].id,
        name="Quaderno premium",
        price_cents=1290,
        booking_count=0,
    )
    db_session.add(product)
    await db_session.flush()
    variant = ProductVariant(
        product_id=product.id,
        label="A4",
        variant_type="size",
        price_cents_override=1490,
        is_available=True,
        sort_order=0,
    )
    db_session.add(variant)
    await db_session.commit()
    return user, shop, product, variant


def mock_stripe_payment(monkeypatch):
    monkeypatch.setattr("app.services.payments.ensure_stripe_configured", lambda: None)
    monkeypatch.setattr(
        "app.services.payments.stripe.Customer.create",
        lambda **kwargs: {"id": "cus_request_test"},
    )
    monkeypatch.setattr(
        "app.services.payments.stripe.PaymentIntent.create",
        lambda **kwargs: {"id": f"pi_{kwargs['metadata']['request_id']}", "client_secret": "secret_request_test"},
    )


@pytest.mark.asyncio
async def test_create_request_and_increment_metrics(client, db_session, monkeypatch):
    user, shop, product, variant = await seed_request_scenario(db_session)
    token = create_access_token(user.id, "user")
    mock_stripe_payment(monkeypatch)

    response = await client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "product_id": str(product.id),
            "variant_id": str(variant.id),
            "quantity": 2,
            "notes": "<b>Mi serve</b> per scuola",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["quantity"] == 2
    assert body["notes"] == "Mi serve per scuola"
    assert body["product"]["name"] == "Quaderno premium"
    assert body["shop"]["shop_name"] == "Cartoleria Richieste"
    assert len(body["pickup_code"]) == 6

    await db_session.refresh(product)
    await db_session.refresh(shop)
    assert product.booking_count == 1
    assert shop.total_requests == 1


@pytest.mark.asyncio
async def test_create_request_validates_variant_and_active_limit(client, db_session, monkeypatch):
    user, _shop, product, variant = await seed_request_scenario(db_session)
    token = create_access_token(user.id, "user")
    mock_stripe_payment(monkeypatch)

    other_variant = ProductVariant(
        product_id=product.id,
        label="Non disponibile",
        variant_type="size",
        is_available=False,
        sort_order=1,
    )
    db_session.add(other_variant)
    await db_session.commit()

    invalid_variant_response = await client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "product_id": str(product.id),
            "variant_id": str(other_variant.id),
        },
    )
    assert invalid_variant_response.status_code == 400

    for _ in range(5):
        create_response = await client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={"product_id": str(product.id), "variant_id": str(variant.id)},
        )
        assert create_response.status_code == 201

    limited_response = await client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": str(product.id)},
    )
    assert limited_response.status_code == 400
    assert "Maximum number of active requests" in limited_response.json()["detail"]


@pytest.mark.asyncio
async def test_request_detail_visible_to_user_and_shop_and_cancel_pending(client, db_session):
    user, shop, product, _variant = await seed_request_scenario(db_session)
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

    user_token = create_access_token(user.id, "user")
    shop_token = create_access_token(shop.id, "shop")

    user_detail = await client.get(
        f"/api/v1/requests/{request.id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert user_detail.status_code == 200

    shop_detail = await client.get(
        f"/api/v1/requests/{request.id}",
        headers={"Authorization": f"Bearer {shop_token}"},
    )
    assert shop_detail.status_code == 200

    cancel_response = await client.post(
        f"/api/v1/requests/{request.id}/cancel",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert cancel_response.status_code == 204

    await db_session.refresh(request)
    assert request.status == "cancelled"


@pytest.mark.asyncio
async def test_user_order_aliases_and_shop_request_list(client, db_session):
    user, shop, product, _variant = await seed_request_scenario(db_session)
    pending_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="111111",
        response_deadline=product.created_at,
        status="pending",
    )
    confirmed_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="222222",
        response_deadline=product.created_at,
        status="confirmed",
    )
    history_request = ProductRequest(
        user_id=user.id,
        shop_id=shop.id,
        product_id=product.id,
        tag_id=product.tag_id,
        quantity=1,
        pickup_code="333333",
        response_deadline=product.created_at,
        status="declined",
    )
    db_session.add_all([history_request, confirmed_request, pending_request])
    await db_session.commit()

    user_token = create_access_token(user.id, "user")
    shop_token = create_access_token(shop.id, "shop")

    active_response = await client.get(
        "/api/v1/users/me/orders/active",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert active_response.status_code == 200
    assert active_response.json()["total"] == 2

    history_response = await client.get(
        "/api/v1/users/me/orders/history",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert history_response.status_code == 200
    assert history_response.json()["total"] == 1

    shop_requests_response = await client.get(
        "/api/v1/shops/me/requests",
        headers={"Authorization": f"Bearer {shop_token}"},
    )
    assert shop_requests_response.status_code == 200
    body = shop_requests_response.json()
    assert body["total"] == 3
    assert body["items"][0]["status"] == "pending"
