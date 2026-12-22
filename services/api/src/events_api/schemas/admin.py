"""Request/response schemas for the M1 admin write endpoints."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator, model_validator

from events_api.schemas.event import EventPublic

ROME = ZoneInfo("Europe/Rome")

EventStatusLiteral = Literal["scheduled", "cancelled", "postponed", "sold_out", "ended"]
PriceTypeLiteral = Literal["free", "paid"]


def _as_rome(value: object) -> object:
    """Naive datetimes are interpreted as Europe/Rome local time."""
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=ROME)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return value  # let pydantic raise a proper validation error
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=ROME)
        return parsed
    return value


def _check_coord_pair(values: dict) -> dict:
    latitude, longitude = values.get("latitude"), values.get("longitude")
    if (latitude is None) != (longitude is None):
        raise ValueError("latitude and longitude must be provided together")
    return values


# --- Venues -------------------------------------------------------------------


class VenueCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    address: str | None = Field(None, max_length=500)
    city: str | None = Field(None, max_length=120)
    province: str | None = Field(None, min_length=2, max_length=2)
    region: str = "Campania"
    country: str = "IT"
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def _coords_come_in_pairs(self) -> "VenueCreate":
        _check_coord_pair(self.model_dump())
        return self


class VenueUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    address: str | None = Field(None, max_length=500)
    city: str | None = Field(None, max_length=120)
    province: str | None = Field(None, min_length=2, max_length=2)
    region: str | None = None
    country: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def _coords_come_in_pairs(self) -> "VenueUpdate":
        _check_coord_pair(self.model_dump())
        return self


# --- Events -------------------------------------------------------------------


class EventCreate(BaseModel):
    venue_id: UUID
    title: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=64)
    starts_at: datetime
    ends_at: datetime | None = None
    description: str | None = None
    lineup_text: str | None = None
    price_type: PriceTypeLiteral = "paid"
    price_min: Decimal | None = Field(None, ge=0)
    price_max: Decimal | None = Field(None, ge=0)
    price_note: str | None = Field(None, max_length=255)
    image_key: str | None = Field(None, max_length=500)
    status: EventStatusLiteral = "scheduled"
    published: bool = False

    @field_validator("starts_at", "ends_at", mode="before")
    @classmethod
    def _interpret_naive_times_as_rome(cls, value: object) -> object:
        return _as_rome(value)


class EventUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=300)
    category: str | None = Field(None, min_length=1, max_length=64)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    description: str | None = None
    lineup_text: str | None = None
    price_type: PriceTypeLiteral | None = None
    price_min: Decimal | None = Field(None, ge=0)
    price_max: Decimal | None = Field(None, ge=0)
    price_note: str | None = Field(None, max_length=255)
    image_key: str | None = Field(None, max_length=500)
    status: EventStatusLiteral | None = None
    published: bool | None = None

    @field_validator("starts_at", "ends_at", mode="before")
    @classmethod
    def _interpret_naive_times_as_rome(cls, value: object) -> object:
        return _as_rome(value)


class EventAdmin(EventPublic):
    """Public event payload plus fields only admins should see."""

    published: bool


# --- Ticket links -------------------------------------------------------------


class TicketLinkCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    label: str | None = Field(None, max_length=120)
    source: str | None = Field(None, max_length=64)
    is_primary: bool = False
    position: int = 0


# --- Image uploads -------------------------------------------------------------


class ImageUploadRequest(BaseModel):
    content_type: Literal["image/jpeg", "image/png", "image/webp"]


class ImageUploadResponse(BaseModel):
    object_key: str
    upload_url: str
    expires_minutes: int = 10
