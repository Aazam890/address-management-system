"""
app/services/address_service.py

Business logic layer - orchestrates the repository and geospatial calculations.
"""

import logging
from typing import Sequence

from app.models.address import Address
from app.repositories.address_repository import AddressRepository
from app.schemas.address import AddressCreate, AddressUpdate

logger = logging.getLogger(__name__)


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
        address = await self._repo.create(payload)
        logger.info("Address created successfully | id=%d", address.id)
        return address

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_address(self, address_id: int) -> Address:
        """
        Return an address by id.

        Raises:
            ValueError: if no address with the given id exists.
        """
        address = await self._repo.get_by_id(address_id)
        if address is None:
            logger.warning("Address not found | id=%d", address_id)
            raise ValueError(f"Address with id={address_id} not found")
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

