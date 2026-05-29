"""
app/services/address_service.py

Business logic layer - orchestrates the repository and geospatial calculations.
"""

import logging
from typing import Sequence
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
from fastapi.exceptions import HTTPException

from app.models.address import Address
from app.repositories.address_repository import AddressRepository
from app.schemas.address import AddressCreate, AddressUpdate, NearbyAddressResponse, NearbyQuery

logger = logging.getLogger(__name__)


geolocator = Nominatim(user_agent="address-book-app/1.0")

def _geocode(address_data: AddressCreate) -> tuple[float, float] | None:
    query = f"{address_data.street}, {address_data.city}, {address_data.country}"
    try:
        location = geolocator.geocode(query, timeout=5)
        if location:
            return location.latitude, location.longitude
    except Exception as e:
        logger.warning(f"Geocoding failed for {query}: {e}")
    return None


class AddressService:
    """Encapsulates all business logic for address management."""

    def __init__(self, repository: AddressRepository) -> None:
        self._repo = repository

    # ── Create ────────────────────────────────────────────────────────────────

    async def create_address(self, payload: AddressCreate) -> Address:
        """Validate and persist a new address."""
        logger.info(
            "Creating address | street='%s' city='%s' lat=%s lng=%s",
            payload.street,
            payload.city,
            payload.latitude,
            payload.longitude,
        )

        if not payload.latitude or not payload.longitude:
            coords = _geocode(payload)
            if not coords:
                raise ValueError("Could not geocode address - please provide latitude and longitude")
            payload.latitude, payload.longitude = coords        

        address = await self._repo.create(payload)
        logger.info("Address created successfully | id=%d", address.id)
        return address

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_address(self, address_id: int) -> Address:
        """
        Return an address by id.

        Raises:
            HTTPException: if no address with the given id exists.
        """
        address = await self._repo.get_by_id(address_id)
        if address is None:
            logger.warning("Address not found | id=%d", address_id)
            raise HTTPException(
            status_code=404,
            detail=f"Address with id {address_id} not found"
        )
        return address

    async def list_addresses(self, skip: int = 0, limit: int = 100) -> Sequence[Address]:
        """Return a paginated list of all addresses."""
        logger.info("Listing addresses | skip=%d limit=%d", skip, limit)
        return await self._repo.get_all(skip=skip, limit=limit)

    # ── Update ────────────────────────────────────────────────────────────────

    async def update_address(self, address_id: int, payload: AddressUpdate) -> Address:
        """
        Partially update an existing address.

        Raises:
            ValueError: if the address does not exist.
        """
        logger.info("Updating address | id=%d", address_id)

        if not payload.latitude or not payload.longitude:
            coords = _geocode(payload)
            if not coords:
                raise ValueError("Could not geocode address - please provide latitude and longitude")
            payload.latitude, payload.longitude = coords  

        address = await self.get_address(address_id)
        updated = await self._repo.update(address, payload)
        logger.info("Address updated | id=%d", address_id)
        return updated

    # ── Delete ────────────────────────────────────────────────────────────────

    async def delete_address(self, address_id: int) -> None:
        """
        Delete an address by id.

        Raises:
            ValueError: if the address does not exist.
        """
        logger.info("Deleting address | id=%d", address_id)
        address = await self.get_address(address_id)
        await self._repo.delete(address)
        logger.info("Address deleted | id=%d", address_id)

    # ── Nearby ────────────────────────────────────────────────────────────────

    async def find_nearby(self, query: NearbyQuery) -> list[NearbyAddressResponse]:
        """
        Return all addresses within `query.distance_km` kilometres of the
        supplied coordinates, sorted by ascending distance.

        The geodesic distance is calculated using geopy, which uses the
        Vincenty method on the WGS-84 ellipsoid - more accurate than a
        flat-earth Haversine approximation.

        Args:
            query: Validated NearbyQuery containing origin lat/lng and radius.

        Returns:
            List of NearbyAddressResponse sorted by distance ascending.
        """
        logger.info(
            "Searching for nearby addresses | lat=%s lng=%s radius_km=%s",
            query.latitude,
            query.longitude,
            query.distance_km,
        )

        all_addresses = await self._repo.get_all_for_nearby()
        origin = (query.latitude, query.longitude)

        results: list[NearbyAddressResponse] = []
        for addr in all_addresses:
            dest = (addr.latitude, addr.longitude)
            try:
                distance_km = geodesic(origin, dest).kilometers
            except Exception as exc:
                logger.warning(
                    "Could not compute distance for address id=%d | error=%s",
                    addr.id,
                    exc,
                )
                continue

            if distance_km <= query.distance_km:
                results.append(
                    NearbyAddressResponse(
                        **{
                            col.name: getattr(addr, col.name)
                            for col in addr.__table__.columns
                        },
                        distance_km=round(distance_km, 4),
                    )
                )

        results.sort(key=lambda r: r.distance_km)
        logger.info(
            "Nearby search complete | found=%d within_km=%s",
            len(results),
            query.distance_km,
        )
        return results

