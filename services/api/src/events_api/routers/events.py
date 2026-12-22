from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from events_api.db.session import get_db
from events_api.models.enums import EventStatus
from events_api.models.event import Event, TicketLink
from events_api.models.venue import Venue
from events_api.schemas.event import EventPublic
from events_api.services.public import event_to_public

router = APIRouter(prefix="/events", tags=["events"])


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
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Event not found")
    return event_to_public(event)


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
