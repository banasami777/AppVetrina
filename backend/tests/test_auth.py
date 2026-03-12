import pytest
from fastapi import HTTPException

from app.api.deps import get_current_shop_from_token, get_current_user_from_token


@pytest.mark.asyncio
async def test_register_user_returns_tokens(client):
    response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "maria@example.com",
            "password": "supersecret123",
            "full_name": "Maria Rossi",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "user"
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


@pytest.mark.asyncio
async def test_register_shop_returns_tokens(client):
    response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "negozio@example.com",
            "password": "supersecret123",
            "shop_name": "Cartoleria Lago",
            "address": "Via Roma 10, Bracciano",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "shop"


@pytest.mark.asyncio
async def test_login_returns_tokens_for_existing_user(client):
    await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "anna@example.com",
            "password": "supersecret123",
            "full_name": "Anna Bianchi",
        },
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "anna@example.com",
            "password": "supersecret123",
        },
    )

    assert response.status_code == 200
    assert response.json()["role"] == "user"


@pytest.mark.asyncio
async def test_refresh_rotates_refresh_token(client):
    register_response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "luca@example.com",
            "password": "supersecret123",
            "full_name": "Luca Verdi",
        },
    )
    first_refresh_token = register_response.json()["refresh_token"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh_token},
    )

    assert refresh_response.status_code == 200
    rotated_refresh_token = refresh_response.json()["refresh_token"]
    assert rotated_refresh_token != first_refresh_token

    old_token_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh_token},
    )
    assert old_token_response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client):
    register_response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "bottega@example.com",
            "password": "supersecret123",
            "shop_name": "Bottega Centro",
            "address": "Piazza Mazzini 3, Bracciano",
        },
    )
    refresh_token = register_response.json()["refresh_token"]

    logout_response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert logout_response.status_code == 204

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401


@pytest.mark.asyncio
async def test_role_dependencies_accept_correct_role_and_reject_wrong_one(client, db_session):
    register_user_response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "utente@example.com",
            "password": "supersecret123",
            "full_name": "Utente Test",
        },
    )
    user_access_token = register_user_response.json()["access_token"]

    register_shop_response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "shop@example.com",
            "password": "supersecret123",
            "shop_name": "Shop Test",
            "address": "Via Test 1, Bracciano",
        },
    )
    shop_access_token = register_shop_response.json()["access_token"]

    user = await get_current_user_from_token(user_access_token, db_session)
    shop = await get_current_shop_from_token(shop_access_token, db_session)

    assert user.email == "utente@example.com"
    assert shop.owner_email == "shop@example.com"

    with pytest.raises(HTTPException) as user_exc:
        await get_current_user_from_token(shop_access_token, db_session)
    assert user_exc.value.status_code == 403

    with pytest.raises(HTTPException) as shop_exc:
        await get_current_shop_from_token(user_access_token, db_session)
    assert shop_exc.value.status_code == 403
