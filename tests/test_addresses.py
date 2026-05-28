"""
tests/test_addresses.py

Integration-style tests for the address endpoints.

Each test function gets a fresh in-memory database via fixtures defined
in conftest.py, so tests are fully isolated and order-independent.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

# ── Helpers ───────────────────────────────────────────────────────────────────

LONDON_PAYLOAD = {
    "house_number": "221B",
    "street": "Baker St",
    "city": "London",
    "state": "England",
    "country": "GB",
    "postal_code": "NW1 6XE",
    "latitude": 51.5237,
    "longitude": -0.1585,
}

MANCHESTER_PAYLOAD = {
    "street": "Deansgate",
    "city": "Manchester",
    "state": "England",
    "country": "GB",
    "latitude": 53.4808,
    "longitude": -2.2426,
}


async def _create_address(client: AsyncClient, payload: dict) -> dict:
    response = await client.post("/api/v1/addresses", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


# ── Health ────────────────────────────────────────────────────────────────────


async def test_health_check(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ── Create ────────────────────────────────────────────────────────────────────


async def test_create_address_success(client: AsyncClient) -> None:
    data = await _create_address(client, LONDON_PAYLOAD)
    assert data["id"] == 1
    assert data["street"] == "Baker St"
    assert data["city"] == "London"
    assert data["latitude"] == 51.5237
    assert data["longitude"] == -0.1585
    assert "created_at" in data
    assert "updated_at" in data


async def test_create_address_optional_fields_absent(client: AsyncClient) -> None:
    """house_number and postal_code are optional – should succeed without them."""
    data = await _create_address(client, MANCHESTER_PAYLOAD)
    assert data["house_number"] is None
    assert data["postal_code"] is None


async def test_create_address_invalid_latitude(client: AsyncClient) -> None:
    payload = {**LONDON_PAYLOAD, "latitude": 999.0}
    response = await client.post("/api/v1/addresses", json=payload)
    assert response.status_code == 422


async def test_create_address_invalid_longitude(client: AsyncClient) -> None:
    payload = {**LONDON_PAYLOAD, "longitude": -999.0}
    response = await client.post("/api/v1/addresses", json=payload)
    assert response.status_code == 422


async def test_create_address_missing_required_field(client: AsyncClient) -> None:
    payload = {**LONDON_PAYLOAD}
    del payload["street"]
    response = await client.post("/api/v1/addresses", json=payload)
    assert response.status_code == 422


# ── Read ──────────────────────────────────────────────────────────────────────


async def test_get_address_success(client: AsyncClient) -> None:
    created = await _create_address(client, LONDON_PAYLOAD)
    response = await client.get(f"/api/v1/addresses/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


async def test_get_address_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/addresses/9999")
    assert response.status_code == 404


async def test_list_addresses(client: AsyncClient) -> None:
    await _create_address(client, LONDON_PAYLOAD)
    await _create_address(client, MANCHESTER_PAYLOAD)
    response = await client.get("/api/v1/addresses")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_list_addresses_pagination(client: AsyncClient) -> None:
    await _create_address(client, LONDON_PAYLOAD)
    await _create_address(client, MANCHESTER_PAYLOAD)
    response = await client.get("/api/v1/addresses?skip=1&limit=1")
    assert response.status_code == 200
    assert len(response.json()) == 1


# ── Update ────────────────────────────────────────────────────────────────────


async def test_update_address_partial(client: AsyncClient) -> None:
    created = await _create_address(client, LONDON_PAYLOAD)
    response = await client.patch(
        f"/api/v1/addresses/{created['id']}",
        json={"city": "Westminster"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["city"] == "Westminster"
    assert data["street"] == "Baker St"   # unchanged


async def test_update_address_coordinates(client: AsyncClient) -> None:
    created = await _create_address(client, LONDON_PAYLOAD)
    response = await client.patch(
        f"/api/v1/addresses/{created['id']}",
        json={"latitude": 51.5100, "longitude": -0.1200},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["latitude"] == 51.5100
    assert data["longitude"] == -0.1200


async def test_update_address_not_found(client: AsyncClient) -> None:
    response = await client.patch("/api/v1/addresses/9999", json={"city": "X"})
    assert response.status_code == 404


async def test_update_address_empty_body(client: AsyncClient) -> None:
    """Sending no fields should fail validation (model_validator)."""
    created = await _create_address(client, LONDON_PAYLOAD)
    response = await client.patch(f"/api/v1/addresses/{created['id']}", json={})
    assert response.status_code == 422


# ── Delete ────────────────────────────────────────────────────────────────────


async def test_delete_address_success(client: AsyncClient) -> None:
    created = await _create_address(client, LONDON_PAYLOAD)
    response = await client.delete(f"/api/v1/addresses/{created['id']}")
    assert response.status_code == 204

    # Verify it's gone
    response = await client.get(f"/api/v1/addresses/{created['id']}")
    assert response.status_code == 404


async def test_delete_address_not_found(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/addresses/9999")
    assert response.status_code == 404


# ── Nearby ────────────────────────────────────────────────────────────────────


async def test_nearby_finds_close_address(client: AsyncClient) -> None:
    """London should be found within 1 km of itself."""
    await _create_address(client, LONDON_PAYLOAD)
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 51.5237, "longitude": -0.1585, "distance_km": 1.0},
    )
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["city"] == "London"
    assert results[0]["distance_km"] < 1.0


async def test_nearby_excludes_far_address(client: AsyncClient) -> None:
    """Manchester (~300 km from London) should NOT appear in a 50 km radius."""
    await _create_address(client, LONDON_PAYLOAD)
    await _create_address(client, MANCHESTER_PAYLOAD)
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 51.5237, "longitude": -0.1585, "distance_km": 50.0},
    )
    assert response.status_code == 200
    results = response.json()
    cities = [r["city"] for r in results]
    assert "London" in cities
    assert "Manchester" not in cities


async def test_nearby_sorted_by_distance(client: AsyncClient) -> None:
    """Closer addresses should appear first."""
    await _create_address(client, LONDON_PAYLOAD)
    await _create_address(client, MANCHESTER_PAYLOAD)
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 51.5237, "longitude": -0.1585, "distance_km": 500.0},
    )
    assert response.status_code == 200
    results = response.json()
    distances = [r["distance_km"] for r in results]
    assert distances == sorted(distances)


async def test_nearby_empty_when_none_in_radius(client: AsyncClient) -> None:
    """No results when all addresses are outside the radius."""
    await _create_address(client, MANCHESTER_PAYLOAD)
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 51.5237, "longitude": -0.1585, "distance_km": 5.0},
    )
    assert response.status_code == 200
    assert response.json() == []


async def test_nearby_invalid_latitude(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 999, "longitude": 0, "distance_km": 10},
    )
    assert response.status_code == 422


async def test_nearby_zero_distance_rejected(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/addresses/nearby",
        params={"latitude": 51.5, "longitude": -0.1, "distance_km": 0},
    )
    assert response.status_code == 422
