"""
app/models/address.py

SQLAlchemy ORM model for the `addresses` table.

Only fields that **cannot** be derived or computed are stored here.  
Coordinates (latitude / longitude) are required so that geospatial queries
work without a third-party geocoding call.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Address(Base):
    """
    Represents a physical address with geographic coordinates.

    Columns
    -------
    id              Auto-incrementing primary key.
    house_number    Optional - many addresses omit this (e.g. rural routes).
    street          Street name and type (e.g. "Main St").
    city            City or locality.
    state           State / province / region.
    country         Country name or ISO-3166 alpha-2 code.
    postal_code     Optional - not all jurisdictions use postal codes.
    latitude        Decimal degrees - WGS-84 coordinate system.
    longitude       Decimal degrees - WGS-84 coordinate system.
    created_at      UTC timestamp set automatically on INSERT.
    updated_at      UTC timestamp updated automatically on every UPDATE.
    """

    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # ── Address fields ────────────────────────────────────────────────────────
    house_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    street: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # ── Coordinates (required for distance-based queries) ─────────────────────
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    # ── Audit timestamps ──────────────────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Address id={self.id} "
            f"street='{self.street}' city='{self.city}' "
            f"lat={self.latitude} lng={self.longitude}>"
        )
