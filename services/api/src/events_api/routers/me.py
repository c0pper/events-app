from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from events_api.core.auth import get_current_user
from events_api.db.session import get_db
from events_api.models.event import Event
from events_api.models.social import FollowedVenue, SavedEvent
from events_api.models.user import User
from events_api.models.venue import Venue
from events_api.schemas.auth import UserExport, UserPublic
from events_api.schemas.event import EventPublic
from events_api.schemas.venue import VenuePublic
from events_api.services.public import event_to_public, venue_to_public

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserPublic)
async def get_me(user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(user)


@router.get("/export", response_model=UserExport)
async def export_me(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UserExport:
    saved_ids = (
        await db.execute(
            select(SavedEvent.event_id).where(SavedEvent.user_id == user.id)
        )
    ).scalars().all()
    followed_ids = (
        await db.execute(
            select(FollowedVenue.venue_id).where(FollowedVenue.user_id == user.id)
        )
    ).scalars().all()
    return UserExport(
        user=UserPublic.model_validate(user),
        saved_event_ids=list(saved_ids),
        followed_venue_ids=list(followed_ids),
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> None:
    await db.delete(user)
    await db.commit()


@router.get("/saved-events", response_model=list[EventPublic])
async def list_saved_events(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[EventPublic]:
    result = await db.execute(
        select(Event)
        .join(SavedEvent, SavedEvent.event_id == Event.id)
        .where(SavedEvent.user_id == user.id)
        .options(selectinload(Event.ticket_links), selectinload(Event.venue))
        .order_by(SavedEvent.created_at.desc())
    )
    return [event_to_public(event) for event in result.scalars().all()]


@router.post(
    "/saved-events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def save_event(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    if await db.get(Event, event_id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
    if await db.get(SavedEvent, (user.id, event_id)) is None:
        db.add(SavedEvent(user_id=user.id, event_id=event_id))
        await db.commit()


@router.delete(
    "/saved-events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def unsave_event(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    saved = await db.get(SavedEvent, (user.id, event_id))
    if saved is None:
        raise HTTPException(status_code=404, detail="Saved event not found")
    await db.delete(saved)
    await db.commit()


@router.get("/followed-venues", response_model=list[VenuePublic])
async def list_followed_venues(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[VenuePublic]:
    result = await db.execute(
        select(Venue)
        .join(FollowedVenue, FollowedVenue.venue_id == Venue.id)
        .where(FollowedVenue.user_id == user.id)
        .order_by(FollowedVenue.created_at.desc())
    )
    return [venue_to_public(venue) for venue in result.scalars().all()]


@router.post(
    "/followed-venues/{venue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def follow_venue(
    venue_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    if await db.get(Venue, venue_id) is None:
        raise HTTPException(status_code=404, detail="Venue not found")
    if await db.get(FollowedVenue, (user.id, venue_id)) is None:
        db.add(FollowedVenue(user_id=user.id, venue_id=venue_id))
        await db.commit()


@router.delete(
    "/followed-venues/{venue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def unfollow_venue(
    venue_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    followed = await db.get(FollowedVenue, (user.id, venue_id))
    if followed is None:
        raise HTTPException(status_code=404, detail="Followed venue not found")
    await db.delete(followed)
    await db.commit()
