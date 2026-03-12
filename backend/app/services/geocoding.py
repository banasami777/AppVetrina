from typing import Any

import httpx

from app.config import get_settings


settings = get_settings()


async def geocode_address(address: str) -> tuple[float, float] | None:
    if not settings.google_maps_api_key:
        return None

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={
                "address": address,
                "key": settings.google_maps_api_key,
            },
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

    if payload.get("status") != "OK" or not payload.get("results"):
        return None

    location = payload["results"][0]["geometry"]["location"]
    return (location["lat"], location["lng"])
