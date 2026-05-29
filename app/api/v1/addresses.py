"""
app/api/v1/addresses.py

FastAPI router for all address-related endpoints (API version 1).
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.repositories.address_repository import AddressRepository
from app.schemas.address import (
    AddressCreate,
    AddressResponse,
    AddressUpdate,
    NearbyAddressResponse,
    NearbyQuery
)
from app.services.address_service import AddressService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/addresses", tags=["Addresses"])


# ── Dependency helpers ────────────────────────────────────────────────────────


def get_service(db: AsyncSession = Depends(get_db)) -> AddressService:
    """Build the service with its repository for the current request."""
    return AddressService(AddressRepository(db))


# ── Create ────────────────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new address",
)
async def create_address(
    payload: AddressCreate,
    service: AddressService = Depends(get_service),
) -> AddressResponse:
    """
    Create a new address entry.

    - **latitude** and **longitude** are required (WGS-84 decimal degrees).
    - **house_number** and **postal_code** are optional.
    """
    logger.info("POST /addresses | street='%s' city='%s'", payload.street, payload.city)
    address = await service.create_address(payload)
    return AddressResponse.model_validate(address)


# ── List ──────────────────────────────────────────────────────────────────────


@router.get(
    "",
    response_model=list[AddressResponse],
    summary="List all addresses",
)
async def list_addresses(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=100, ge=1, le=500, description="Max records to return"),
    service: AddressService = Depends(get_service),
) -> list[AddressResponse]:
    """Return a paginated list of all stored addresses."""
    logger.info("GET /addresses | skip=%d limit=%d", skip, limit)
    addresses = await service.list_addresses(skip=skip, limit=limit)
    return [AddressResponse.model_validate(a) for a in addresses]


# ── Nearby ────────────────────────────────────────────────────────────────────


@router.get(
    "/nearby",
    response_model=list[NearbyAddressResponse],
    summary="Find addresses within a given distance",
)
async def find_nearby(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Origin latitude"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Origin longitude"),
    distance_km: float = Query(..., gt=0, le=20_000, description="Search radius in km"),
    service: AddressService = Depends(get_service),
) -> list[NearbyAddressResponse]:
    """
    Return all addresses within **distance_km** kilometres of the supplied
    coordinates, ordered by ascending distance.

    The distance is calculated using the geodesic (WGS-84 ellipsoid) method.
    """
    logger.info(
        "GET /addresses/nearby | lat=%s lng=%s radius_km=%s",
        latitude, longitude, distance_km,
    )
    query = NearbyQuery(latitude=latitude, longitude=longitude, distance_km=distance_km)
    return await service.find_nearby(query)


# ── Get by id ─────────────────────────────────────────────────────────────────


@router.get(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Retrieve a single address",
)
async def get_address(
    address_id: int,
    service: AddressService = Depends(get_service),
) -> AddressResponse:
    """Return the address identified by **address_id**."""
    logger.info("GET /addresses/%d", address_id)
    try:
        address = await service.get_address(address_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return AddressResponse.model_validate(address)


# ── Update ────────────────────────────────────────────────────────────────────


@router.patch(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Partially update an address",
)
async def update_address(
    address_id: int,
    payload: AddressUpdate,
    service: AddressService = Depends(get_service),
) -> AddressResponse:
    """
    Update one or more fields of an existing address (PATCH semantics).

    Only the fields provided in the request body will be modified.
    """
    logger.info("PATCH /addresses/%d", address_id)
    try:
        address = await service.update_address(address_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return AddressResponse.model_validate(address)


# ── Delete ────────────────────────────────────────────────────────────────────


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an address",
)
async def delete_address(
    address_id: int,
    service: AddressService = Depends(get_service),
) -> None:
    """Permanently remove the address identified by **address_id**."""
    logger.info("DELETE /addresses/%d", address_id)
    try:
        await service.delete_address(address_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
