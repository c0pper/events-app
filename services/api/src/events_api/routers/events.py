from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from geoalchemy2 import WKTElement
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from events_api.db.session import get_db
from events_api.models.enums import EventStatus
from events_api.models.event import Event, OutboundClickAggregate, TicketLink
from events_api.models.venue import Venue
from events_api.schemas.event import EventPublic
from events_api.services.public import event_to_public

router = APIRouter(prefix="/events", tags=["events"])


def _center_point(latitude: float, longitude: float) -> WKTElement:
    return WKTElement(f"POINT({longitude} {latitude})", srid=4326)


@router.get("", response_model=list[EventPublic])
async def list_events(
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = Query(None),
    q: str | None = Query(None, max_length=200),
    city: str | None = Query(None, max_length=120),
    province: str | None = Query(None, min_length=2, max_length=2),
    category: str | None = Query(None, max_length=64),
    free_only: bool = Query(False),
    latitude: float | None = Query(None, ge=-90, le=90),
    longitude: float | None = Query(None, ge=-180, le=180),
    radius_km: float | None = Query(None, gt=0, le=200),
    sort: Literal["soonest", "nearest"] = Query("soonest"),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[EventPublic]:
    has_center = latitude is not None and longitude is not None
    if radius_km is not None and not has_center:
        raise HTTPException(
            status_code=422, detail="radius_km requires latitude and longitude"
        )
    if sort == "nearest" and not has_center:
        raise HTTPException(
            status_code=422, detail="sort=nearest requires latitude and longitude"
        )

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

    if city is not None or q is not None or province is not None or has_center:
        query = query.join(Venue, Event.venue_id == Venue.id)
    if city is not None:
        query = query.where(Venue.city.ilike(city))
    if province is not None:
        query = query.where(Venue.province == province.upper())
    if q is not None:
        needle = f"%{q.strip()}%"
        query = query.where(
            or_(
                Event.title.ilike(needle),
                Event.category.ilike(needle),
                Event.lineup_text.ilike(needle),
                Venue.name.ilike(needle),
                Venue.city.ilike(needle),
            )
        )
    if has_center:
        center = _center_point(latitude, longitude)
        if radius_km is not None:
            # geo filters and distance sorting only make sense for pinned venues
            query = query.where(Venue.location.isnot(None))
            query = query.where(Venue.location.ST_DWithin(center, radius_km * 1000))
            if sort == "nearest":
                query = query.order_by(Venue.location.ST_Distance(center))
            else:
                query = query.order_by(Event.starts_at.asc())
        elif sort == "nearest":
            query = query.where(Venue.location.isnot(None))
            query = query.order_by(Venue.location.ST_Distance(center))
        else:
            query = query.order_by(Event.starts_at.asc())
    else:
        query = query.order_by(Event.starts_at.asc())

    query = query.limit(limit)
    result = await db.execute(query)
    return [event_to_public(event) for event in result.scalars().all()]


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
        raise HTTPException(status_code=404, detail="Event not found")
    return event_to_public(event)


@router.post("/{ticket_link_id}/click", response_model=dict[str, int])
async def record_click(ticket_link_id: UUID, db: AsyncSession = Depends(get_db)) -> dict[str, int]:
    link = await db.get(TicketLink, ticket_link_id)
    if link is None:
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
