"""
app/repositories/address_repository.py

Data-access layer for the Address model.

All database I/O lives here; the service layer never imports SQLAlchemy
directly.  This keeps business logic decoupled from persistence details and
makes the repository easy to swap out in tests.
"""

import logging
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.address import Address
from app.schemas.address import AddressCreate, AddressUpdate

logger = logging.getLogger(__name__)


class AddressRepository:
    """CRUD operations for the `addresses` table."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ── Create ────────────────────────────────────────────────────────────────

    async def create(self, payload: AddressCreate) -> Address:
        """Persist a new address and return the ORM object with its auto-generated id."""
        address = Address(**payload.model_dump())
        self._db.add(address)
        await self._db.flush()   # populate id without committing yet
        await self._db.refresh(address)
        logger.debug("Created address | id=%d street='%s'", address.id, address.street)
        return address

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_by_id(self, address_id: int) -> Address | None:
        """Return a single address by primary key, or None if not found."""
        result = await self._db.execute(
            select(Address).where(Address.id == address_id)
        )
        address = result.scalar_one_or_none()
        if address:
            logger.debug("Fetched address | id=%d", address.id)
        else:
            logger.debug("Address not found | id=%d", address_id)
        return address

    async def get_all(self, skip: int = 0, limit: int = 100) -> Sequence[Address]:
        """Return a paginated list of all addresses."""
        result = await self._db.execute(
            select(Address).offset(skip).limit(limit).order_by(Address.id)
        )
        addresses = result.scalars().all()
        logger.debug("Fetched %d addresses (skip=%d, limit=%d)", len(addresses), skip, limit)
        return addresses

    async def get_all_for_nearby(self) -> Sequence[Address]:
        """
        Fetch all addresses for in-process geodesic filtering.
        """
        result = await self._db.execute(select(Address))
        return result.scalars().all()

    # ── Update ────────────────────────────────────────────────────────────────

    async def update(self, address: Address, payload: AddressUpdate) -> Address:
        """Apply PATCH-style partial update only non-None payload fields are written."""
        changes = payload.model_dump(exclude_none=True)
        for field, value in changes.items():
            setattr(address, field, value)
        await self._db.flush()
        await self._db.refresh(address)
        logger.debug(
            "Updated address | id=%d fields=%s", address.id, list(changes.keys())
        )
        return address

    # ── Delete ────────────────────────────────────────────────────────────────

    async def delete(self, address: Address) -> None:
        """Remove the address row from the database."""
        await self._db.delete(address)
        await self._db.flush()
        logger.debug("Deleted address | id=%d", address.id)
