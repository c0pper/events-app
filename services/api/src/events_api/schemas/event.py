from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, HttpUrl

from events_api.schemas.venue import VenuePublic


class TicketLinkPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: HttpUrl
    label: str | None = None
    source: str | None = None
    is_primary: bool = False


class EventPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    venue_id: UUID
    venue: VenuePublic | None = None
    title: str
    description: str | None = None
    category: str
    starts_at: datetime
    ends_at: datetime | None = None
    lineup_text: str | None = None
    price_type: str
    price_min: Decimal | None = None
    price_max: Decimal | None = None
    price_note: str | None = None
    image_url: str | None = None
    status: str
    ticket_links: list[TicketLinkPublic] = []
