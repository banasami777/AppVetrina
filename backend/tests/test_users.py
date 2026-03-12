import pytest


@pytest.mark.asyncio
async def test_get_users_me_returns_current_user(client):
    register_response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "utente@example.com",
            "password": "supersecret123",
            "full_name": "Utente Demo",
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "utente@example.com"
    assert body["full_name"] == "Utente Demo"
    assert body["latitude"] is None
    assert body["longitude"] is None


@pytest.mark.asyncio
async def test_patch_users_me_updates_profile_fields(client):
    register_response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "marta@example.com",
            "password": "supersecret123",
            "full_name": "Marta Rossi",
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "full_name": "Marta R.",
            "phone": "+39061234567",
            "avatar_url": "https://example.com/avatar.jpg",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["full_name"] == "Marta R."
    assert body["phone"] == "+39061234567"
    assert body["avatar_url"] == "https://example.com/avatar.jpg"


@pytest.mark.asyncio
async def test_patch_users_me_location_updates_coordinates(client):
    register_response = await client.post(
        "/api/v1/auth/register/user",
        json={
            "email": "geo@example.com",
            "password": "supersecret123",
            "full_name": "Geo User",
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.patch(
        "/api/v1/users/me/location",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "latitude": 42.1034,
            "longitude": 12.1762,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["latitude"] == 42.1034
    assert body["longitude"] == 12.1762


@pytest.mark.asyncio
async def test_user_endpoints_reject_shop_token(client):
    register_response = await client.post(
        "/api/v1/auth/register/shop",
        json={
            "email": "shop-user@example.com",
            "password": "supersecret123",
            "shop_name": "Shop Token",
            "address": "Via Roma 1, Bracciano",
        },
    )
    access_token = register_response.json()["access_token"]

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 403
