"""
app/schemas/address.py

Pydantic v2 schemas that define the public API contract.

Design decisions:
  - `house_number` and `postal_code` are truly optional at the API boundary.
  - `latitude` and `longitude` are required on CREATE so distance queries
    work without a geocoding round-trip.
  - `AddressUpdate` uses `Optional` everywhere (PATCH semantics – send only
    changed fields).
  - Validation is applied at the schema boundary (point 5 of the brief),
    not inside business logic.
"""

from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ── Coordinate helpers ────────────────────────────────────────────────────────

Latitude = Annotated[float, Field(ge=-90.0, le=90.0, description="WGS-84 latitude in decimal degrees")]
Longitude = Annotated[float, Field(ge=-180.0, le=180.0, description="WGS-84 longitude in decimal degrees")]


# ── Request schemas ───────────────────────────────────────────────────────────

class AddressCreate(BaseModel):
    """Payload for POST /addresses – create a new address."""

    house_number: Optional[str] = Field(
        default=None,
        max_length=20,
        description="House / building number (optional)",
        examples=["42"],
    )
    street: str = Field(
        min_length=1,
        max_length=255,
        description="Street name including type (e.g. 'Baker St')",
        examples=["Baker St"],
    )
    city: str = Field(
        min_length=1,
        max_length=100,
        description="City or locality",
        examples=["London"],
    )
    state: str = Field(
        min_length=1,
        max_length=100,
        description="State, province, or region",
        examples=["England"],
    )
    country: str = Field(
        min_length=1,
        max_length=100,
        description="Country name or ISO-3166 alpha-2 code",
        examples=["GB"],
    )
    postal_code: Optional[str] = Field(
        default=None,
        max_length=20,
        description="Postal / ZIP code (optional)",
        examples=["400601"],
    )
    latitude: Latitude
    longitude: Longitude

    @field_validator("street", "city", "state", "country", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Trim leading/trailing whitespace from string fields."""
        return v.strip() if isinstance(v, str) else v

    @field_validator("country", mode="after")
    @classmethod
    def validate_country_not_blank(cls, v: str) -> str:
        if not v:
            raise ValueError("country must not be blank")
        return v


class AddressUpdate(BaseModel):
    """
    Payload for PATCH /addresses/{id} – all fields are optional (PATCH semantics).

    At least one field must be provided; validated via model_validator.
    """

    house_number: Optional[str] = Field(default=None, max_length=20)
    street: Optional[str] = Field(default=None, min_length=1, max_length=255)
    city: Optional[str] = Field(default=None, min_length=1, max_length=100)
    state: Optional[str] = Field(default=None, min_length=1, max_length=100)
    country: Optional[str] = Field(default=None, min_length=1, max_length=100)
    postal_code: Optional[str] = Field(default=None, max_length=20)
    latitude: Optional[Latitude] = None
    longitude: Optional[Longitude] = None

    @model_validator(mode="after")
    def at_least_one_field(self) -> "AddressUpdate":
        provided = {
            k: v for k, v in self.model_dump().items() if v is not None
        }
        if not provided:
            raise ValueError("At least one field must be provided for update")
        return self

    @field_validator("street", "city", "state", "country", mode="before")
    @classmethod
    def strip_whitespace(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if isinstance(v, str) else v


# ── Response schema ───────────────────────────────────────────────────────────

class AddressResponse(BaseModel):
    """Full address representation returned in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    house_number: Optional[str] = None
    street: str
    city: str
    state: str
    country: str
    postal_code: Optional[str] = None
    latitude: float
    longitude: float
    created_at: str = Field(description="ISO-8601 UTC timestamp")
    updated_at: str = Field(description="ISO-8601 UTC timestamp")

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def serialize_datetime(cls, v: object) -> str:
        """Convert datetime objects to ISO-8601 strings."""
        if hasattr(v, "isoformat"):
            return v.isoformat()
        return str(v)


# ── Nearby query schema ───────────────────────────────────────────────────────

class NearbyAddressResponse(AddressResponse):
    """Address response extended with the distance from the query point."""

    distance_km: float = Field(description="Geodesic distance in kilometres")


class NearbyQuery(BaseModel):
    """Query parameters for the GET /addresses/nearby endpoint."""

    latitude: Latitude
    longitude: Longitude
    distance_km: float = Field(
        gt=0,
        le=20_000,  # half the Earth's circumference
        description="Search radius in kilometres",
        examples=[10.0],
    )