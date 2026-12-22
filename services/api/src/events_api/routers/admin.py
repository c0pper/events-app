"""Minimal M1 admin write endpoints for venues, events and ticket links.

These are protected, role-checked endpoints (no UI yet — the M3 portal and
backoffice replace/expand them). Geocoding happens transparently on venue
writes: manual latitude/longitude always wins; otherwise the address is
geocoded via the ``Geocoder`` boundary when no pin exists yet.
"""

from logging import getLogger
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from geoalchemy2 import WKTElement
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from events_api.core.auth import get_current_admin
from events_api.core.geocoding import Coordinates, Geocoder, get_geocoder
from events_api.core.media import (
    ensure_public_bucket,
    presign_event_image_upload,
    storage_client,
)
from events_api.db.session import get_db
from events_api.models.enums import VenueVerification
from events_api.models.event import Event, TicketLink
from events_api.models.user import User
from events_api.models.venue import Venue
from events_api.schemas.admin import (
    EventAdmin,
    EventCreate,
    EventUpdate,
    ImageUploadRequest,
    ImageUploadResponse,
    TicketLinkCreate,
    VenueCreate,
    VenueUpdate,
)
from events_api.schemas.event import TicketLinkPublic
from events_api.schemas.venue import VenuePublic
from events_api.services.public import event_to_public, venue_to_public

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    # Every admin route requires an authenticated admin account.
    dependencies=[Depends(get_current_admin)],
)

logger = getLogger(__name__)


def _point(coords: Coordinates) -> WKTElement:
    return WKTElement(f"POINT({coords.longitude} {coords.latitude})", srid=4326)


def _venue_payload(venue: Venue) -> VenuePublic:
    return venue_to_public(venue)


def _event_payload(event: Event) -> EventAdmin:
    return EventAdmin(**event_to_public(event).model_dump(), published=event.published)


async def _get_venue_or_404(db: AsyncSession, venue_id: UUID) -> Venue:
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(status_code=404, detail="Venue not found")
    return venue


async def _get_event_or_404(db: AsyncSession, event_id: UUID) -> Event:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


# --- Venues -------------------------------------------------------------------


@router.post("/venues", response_model=VenuePublic, status_code=status.HTTP_201_CREATED)
async def create_venue(
    body: VenueCreate,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    geocoder: Geocoder = Depends(get_geocoder),
) -> VenuePublic:
    coords = Coordinates(body.longitude, body.latitude) if body.latitude is not None else None
    if coords is None:
        coords = await geocoder.geocode(body.address or body.name, body.city)

    venue = Venue(
        name=body.name,
        normalized_name=body.name.lower(),
        address=body.address,
        city=body.city,
        province=body.province,
        region=body.region,
        country=body.country,
        location=_point(coords) if coords else None,
        verification=VenueVerification.verified.value,
        created_by_id=admin.id,
    )
    db.add(venue)
    await db.commit()
    await db.refresh(venue)
    return _venue_payload(venue)


@router.patch("/venues/{venue_id}", response_model=VenuePublic)
async def update_venue(
    venue_id: UUID,
    body: VenueUpdate,
    db: AsyncSession = Depends(get_db),
    geocoder: Geocoder = Depends(get_geocoder),
) -> VenuePublic:
    venue = await _get_venue_or_404(db, venue_id)

    manual_coords = (
        Coordinates(body.longitude, body.latitude) if body.latitude is not None else None
    )
    address_changed = body.address is not None and body.address != venue.address
    city_changed = body.city is not None and body.city != venue.city
    needs_geocode = (
        manual_coords is None and (address_changed or city_changed) and venue.location is None
    )
    coords = manual_coords
    if coords is None and needs_geocode:
        coords = await geocoder.geocode(
            body.address or venue.address or venue.name,
            body.city if body.city is not None else venue.city,
        )
    if coords is not None:
        venue.location = _point(coords)

    for field in ("name", "address", "city", "province", "region", "country"):
        value = getattr(body, field)
        if value is not None:
            setattr(venue, field, value)
    if body.name is not None:
        venue.normalized_name = body.name.lower()

    await db.commit()
    await db.refresh(venue)
    return _venue_payload(venue)


# --- Events -------------------------------------------------------------------


@router.post("/events", response_model=EventAdmin, status_code=status.HTTP_201_CREATED)
async def create_event(
    body: EventCreate,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
) -> EventAdmin:
    await _get_venue_or_404(db, body.venue_id)
    event = Event(created_by_id=admin.id, **body.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return _event_payload(event)


@router.patch("/events/{event_id}", response_model=EventAdmin)
async def update_event(
    event_id: UUID,
    body: EventUpdate,
    db: AsyncSession = Depends(get_db),
) -> EventAdmin:
    event = await _get_event_or_404(db, event_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    await db.commit()
    await db.refresh(event)
    return _event_payload(event)


# --- Ticket links -------------------------------------------------------------


@router.post(
    "/events/{event_id}/ticket-links",
    response_model=TicketLinkPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_ticket_link(
    event_id: UUID,
    body: TicketLinkCreate,
    db: AsyncSession = Depends(get_db),
) -> TicketLinkPublic:
    await _get_event_or_404(db, event_id)
    link = TicketLink(event_id=event_id, **body.model_dump())
    db.add(link)
    await db.flush()  # assign link.id before the primary-clearing query

    if body.is_primary:
        existing = await db.execute(
            select(TicketLink).where(
                TicketLink.event_id == event_id, TicketLink.id != link.id
            )
        )
        for other in existing.scalars():
            other.is_primary = False

    await db.commit()
    await db.refresh(link)
    return TicketLinkPublic.model_validate(link)


@router.delete(
    "/events/{event_id}/ticket-links/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_ticket_link(
    event_id: UUID,
    link_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    link = await db.get(TicketLink, link_id)
    if link is None or link.event_id != event_id:
        raise HTTPException(status_code=404, detail="Ticket link not found")
    await db.delete(link)
    await db.commit()


# --- Image uploads -------------------------------------------------------------


@router.post(
    "/uploads/event-image",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event_image_upload(
    body: ImageUploadRequest,
) -> ImageUploadResponse:
    """Presign a direct upload slot; store the returned key on the event."""
    client = storage_client()
    try:
        ensure_public_bucket(client)
    except Exception as exc:  # minio/urllib3 raise a family of transport errors
        logger.warning("Object storage unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Object storage is not available",
        ) from exc
    object_key, upload_url = presign_event_image_upload(body.content_type)
    return ImageUploadResponse(object_key=object_key, upload_url=upload_url)
