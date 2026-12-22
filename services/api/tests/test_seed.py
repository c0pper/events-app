"""The M1 seed: idempotency, admin bootstrap, and public-API visibility."""

from sqlalchemy import select

from events_api.core.auth import verify_password
from events_api.models.event import Event, TicketLink
from events_api.models.user import User
from events_api.models.venue import Venue
from events_api.seed import run as seed_run

SEED_VENUES = 8
SEED_EVENTS = 12
SEED_TICKET_LINKS = 10


async def _event_ids(db) -> list[str]:
    async with db() as session:
        result = await session.execute(select(Event.id).order_by(Event.title))
        return [str(id_) for id_ in result.scalars()]


async def test_seed_creates_dataset_and_admin(client, api, db):
    stats = seed_run()

    assert stats.admin_created is True
    assert stats.demo_created is True
    assert stats.venues_created == SEED_VENUES
    assert stats.events_created == SEED_EVENTS
    assert stats.ticket_links_created == SEED_TICKET_LINKS
    assert stats.venue_total == SEED_VENUES
    assert stats.event_total == SEED_EVENTS

    async with db() as session:
        admin = (
            await session.execute(select(User).where(User.email == "admin@example.com"))
        ).scalar_one()
        assert admin.is_admin is True
        assert admin.email_verified is True
        assert verify_password("admin-password-123", admin.password_hash)

        demo = (
            await session.execute(select(User).where(User.email == "demo@example.com"))
        ).scalar_one()
        assert demo.is_admin is False
        assert demo.is_consumer is True
        assert demo.email_verified is True
        assert verify_password("demo-password-123", demo.password_hash)


async def test_seed_is_idempotent_without_duplicating(client, api, db):
    seed_run()
    ids_after_first = await _event_ids(db)

    second = seed_run(admin_password="nuova-password")
    ids_after_second = await _event_ids(db)

    assert second.admin_created is False
    assert second.demo_created is False
    assert second.venues_created == 0
    assert second.events_created == 0
    assert second.ticket_links_created == 0
    assert ids_after_second == ids_after_first  # stable identities across runs

    async with db() as session:
        admin = (
            await session.execute(select(User).where(User.email == "admin@example.com"))
        ).scalar_one()
        assert verify_password("nuova-password", admin.password_hash)


async def test_seed_admin_email_is_configurable(client, api, db):
    seed_run(admin_email="root@example.com", admin_password="segreto-123")
    async with db() as session:
        admin = (
            await session.execute(select(User).where(User.email == "root@example.com"))
        ).scalar_one()
        assert admin.is_admin is True


async def test_seed_demo_user_is_configurable(client, api, db):
    seed_run(demo_email="utente@example.com", demo_password="demo-123")
    async with db() as session:
        demo = (
            await session.execute(
                select(User).where(User.email == "utente@example.com")
            )
        ).scalar_one()
        assert demo.is_admin is False
        assert demo.is_consumer is True
        assert verify_password("demo-123", demo.password_hash)

    # the demo account can sign in immediately (verified, no email step)
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "utente@example.com", "password": "demo-123"},
    )
    assert response.status_code == 200, response.text


async def test_seeded_events_appear_in_public_api(client, api):
    seed_run()

    response = await client.get(f"{api}/events")
    assert response.status_code == 200
    items = response.json()

    # 8 scheduled+published events; sold_out/postponed/cancelled/unpublished are filtered
    assert len(items) == 8
    titles = {item["title"] for item in items}
    assert "Neapolis Jazz Night" in titles
    assert "Napoli Ska Explosion" not in titles  # sold_out
    assert "Dark Wavelength Live" not in titles  # postponed
    assert "Silent Disco Napoli" not in titles  # cancelled
    assert "Vomero Christmas Sessions" not in titles  # draft

    # every listed event carries venue coordinates for the map
    for item in items:
        assert item["venue"]["latitude"] is not None
        assert item["venue"]["longitude"] is not None

    # sorted by soonest start
    starts = [item["starts_at"] for item in items]
    assert starts == sorted(starts)


async def test_seeded_ticket_links_appear_on_event_detail(client, api):
    seed_run()

    response = await client.get(f"{api}/events")
    jazz = next(item for item in response.json() if item["title"] == "Neapolis Jazz Night")
    detail = await client.get(f"{api}/events/{jazz['id']}")
    assert detail.status_code == 200

    links = detail.json()["ticket_links"]
    assert len(links) == 2
    primary = next(link for link in links if link["is_primary"])
    assert primary["source"] == "ticketone"
    assert primary["label"] == "Biglietti"


async def test_seeded_venues_have_verified_pins(client, api, db):
    seed_run()
    async with db() as session:
        venues = (await session.execute(select(Venue))).scalars().all()
        assert len(venues) == SEED_VENUES
        assert all(venue.location is not None for venue in venues)
        assert all(venue.verification == "verified" for venue in venues)

        links = (await session.execute(select(TicketLink))).scalars().all()
        assert len(links) == SEED_TICKET_LINKS
