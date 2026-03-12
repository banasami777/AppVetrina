import pytest

from app.services.tag_seed import seed_tags


@pytest.mark.asyncio
async def test_get_tags_returns_seeded_tags_in_order(client, db_session):
    await seed_tags(db_session)
    await db_session.commit()

    response = await client.get("/api/v1/tags")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 11
    assert body[0]["slug"] == "libreria"
    assert body[-1]["slug"] == "altro"
    assert body[0]["sort_order"] < body[-1]["sort_order"]


@pytest.mark.asyncio
async def test_get_tags_returns_empty_list_without_seed(client):
    response = await client.get("/api/v1/tags")

    assert response.status_code == 200
    assert response.json() == []
