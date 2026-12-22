from geoalchemy2.elements import WKBElement, WKTElement
from geoalchemy2.shape import to_shape

from events_api.core.media import media_url
from events_api.models.event import Event
from events_api.models.venue import Venue
from events_api.schemas.event import EventPublic, TicketLinkPublic
from events_api.schemas.venue import VenuePublic


def _point_coords(location: object) -> tuple[float, float] | None:
    if location is None:
        return None
    if isinstance(location, WKBElement | WKTElement):
        point = to_shape(location)
        return float(point.x), float(point.y)
    if isinstance(location, str) and location.startswith("SRID=4326;POINT("):
        coords = location.removeprefix("SRID=4326;POINT(").removesuffix(")").split()
        if len(coords) == 2:
            return float(coords[0]), float(coords[1])
    return None


def venue_to_public(venue: Venue) -> VenuePublic:
    coords = _point_coords(venue.location)
    longitude, latitude = coords if coords else (None, None)
    return VenuePublic(
        id=venue.id,
        name=venue.name,
        address=venue.address,
        city=venue.city,
        province=venue.province,
        region=venue.region,
        country=venue.country,
        verification=venue.verification,
        latitude=latitude,
        longitude=longitude,
    )


def event_to_public(event: Event) -> EventPublic:
    return EventPublic(
        id=event.id,
        venue_id=event.venue_id,
        venue=venue_to_public(event.venue) if event.venue else None,
        title=event.title,
        description=event.description,
        category=event.category,
        starts_at=event.starts_at,
        ends_at=event.ends_at,
        lineup_text=event.lineup_text,
        price_type=event.price_type,
        price_min=event.price_min,
        price_max=event.price_max,
        price_note=event.price_note,
        image_url=media_url(event.image_key),
        status=event.status,
        ticket_links=[TicketLinkPublic.model_validate(link) for link in event.ticket_links],
    )
