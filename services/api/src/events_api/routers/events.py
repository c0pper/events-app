from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from events_api.core.media import media_url
from events_api.db.session import get_db
from events_api.models.enums import EventStatus
from events_api.models.event import Event, TicketLink
from events_api.models.venue import Venue
from events_api.schemas.event import EventPublic, TicketLinkPublic
from events_api.schemas.venue import VenuePublic

router = APIRouter(prefix="/events", tags=["events"])


def _venue_public(venue: Venue) -> VenuePublic:
    latitude = None
    longitude = None
    if venue.location is not None:
        point = venue.location
        if isinstance(point, str) and point.startswith("SRID=4326;POINT("):
            coords = point.removeprefix("SRID=4326;POINT(").removesuffix(")").split()
            if len(coords) == 2:
                longitude, latitude = map(float, coords)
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


def _event_public(event: Event) -> EventPublic:
    return EventPublic(
        id=event.id,
        venue_id=event.venue_id,
        venue=_venue_public(event.venue) if event.venue else None,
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


@router.get("", response_model=list[EventPublic])
async def list_events(
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = Query(None, alias="to"),
    city: str | None = Query(None),
    category: str | None = Query(None),
    free_only: bool = Query(False),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[EventPublic]:
    query = (
        select(Event)
        .options(selectinload(Event.ticket_links), selectinload(Event.venue))
        .where(Event.published.is_(True))
        .where(Event.status == EventStatus.scheduled.value)
    )
    if from_ is not None:
        query = query.where(Event.starts_at >= from_)
    if to is not None:
        query = query.where(Event.starts_at <= to)
    if category is not None:
        query = query.where(Event.category == category)
    if free_only:
        query = query.where(Event.price_type == "free")
    if city is not None:
        query = query.where(Venue.city.ilike(city))
        query = query.join(Venue, Event.venue_id == Venue.id)
    query = query.order_by(Event.starts_at.asc()).limit(limit)
    result = await db.execute(query)
    return [_event_public(event) for event in result.scalars().all()]


@router.get("/{event_id}", response_model=EventPublic)
async def get_event(event_id: UUID, db: AsyncSession = Depends(get_db)) -> EventPublic:
    query = (
        select(Event)
        .options(selectinload(Event.ticket_links), selectinload(Event.venue))
        .where(Event.id == event_id)
        .where(Event.published.is_(True))
    )
    result = await db.execute(query)
    event = result.scalar_one_or_none()
    if event is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Event not found")
    return _event_public(event)


@router.post("/{ticket_link_id}/click", response_model=dict[str, int])
async def record_click(ticket_link_id: UUID, db: AsyncSession = Depends(get_db)) -> dict[str, int]:
    from events_api.models.event import OutboundClickAggregate

    link = await db.get(TicketLink, ticket_link_id)
    if link is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Ticket link not found")

    aggregate = await db.get(OutboundClickAggregate, (link.event_id, ticket_link_id))
    if aggregate is None:
        aggregate = OutboundClickAggregate(
            event_id=link.event_id, ticket_link_id=ticket_link_id, click_count=1
        )
        db.add(aggregate)
    else:
        aggregate.click_count += 1
    await db.commit()
    return {"click_count": aggregate.click_count}
