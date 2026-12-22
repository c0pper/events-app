"""Idempotent seed for M1: admin user + representative Campania data.

Running the seed twice is safe: venues are matched by normalized name, events
by (venue, title, start time) and ticket links by (event, URL); existing rows
are updated in place so IDs stay stable. Event dates are generated relative to
today so the dataset is always "upcoming" for demos.

Usage:
    uv run events-seed
    uv run events-seed --admin-email me@example.com --admin-password 'segreto!'
"""

import argparse
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from logging import getLogger
from zoneinfo import ZoneInfo

from geoalchemy2 import WKTElement
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from events_api.core.auth import hash_password
from events_api.core.config import get_settings
from events_api.models.event import Event, TicketLink
from events_api.models.user import User
from events_api.models.venue import Venue

logger = getLogger(__name__)

ROME = ZoneInfo("Europe/Rome")
DEFAULT_ADMIN_EMAIL = "admin@example.com"
DEFAULT_ADMIN_PASSWORD = "admin-password-123"
DEFAULT_DEMO_EMAIL = "demo@example.com"
DEFAULT_DEMO_PASSWORD = "demo-password-123"

VenueSeed = dict
EventSeed = dict


@dataclass
class SeedStats:
    admin_created: bool
    demo_created: bool
    venues_created: int
    events_created: int
    ticket_links_created: int
    venue_total: int
    event_total: int


def _point(latitude: float, longitude: float) -> WKTElement:
    return WKTElement(f"POINT({longitude} {latitude})", srid=4326)


def _at(days_ahead: int, hour: int, minute: int = 0) -> datetime:
    day = date.today() + timedelta(days=days_ahead)
    return datetime.combine(day, time(hour, minute), tzinfo=ROME)


def _venues() -> list[VenueSeed]:
    """A spread of demo venues across Campania provinces."""

    def venue(
        name: str, address: str, city: str, province: str, latitude: float, longitude: float
    ) -> VenueSeed:
        return {
            "name": name,
            "address": address,
            "city": city,
            "province": province,
            "region": "Campania",
            "country": "IT",
            "location": _point(latitude, longitude),
        }

    return [
        venue("Mergellina Open Air", "Via Caracciolo 45", "Napoli", "NA", 40.8271, 14.2180),
        venue("Circolo Arci Trianon", "Via Foria 42", "Napoli", "NA", 40.8560, 14.2610),
        venue("Vela Club Vomero", "Via Luca Giordano 12", "Napoli", "NA", 40.8456, 14.2331),
        venue("Auditorium Caserta Sound", "Viale Ellittico 30", "Caserta", "CE", 41.1717, 14.3340),
        venue("Salerno Jazz Hub", "Lungomare Trieste 8", "Salerno", "SA", 40.6744, 14.7602),
        venue("Eremo Benevento Live", "Corso Garibaldi 21", "Benevento", "BN", 41.1299, 14.7816),
        venue("Frusta Club Avellino", "Corso Vittorio Emanuele II 45", "Avellino", "AV", 40.9140, 14.7920),
        venue("Docks Pozzuoli", "Via Campi Flegrei 7", "Pozzuoli", "NA", 40.8180, 14.1150),
    ]


def _events() -> list[tuple[str, EventSeed, list[dict]]]:
    """(venue name, event fields, ticket links) with mixed lifecycle states."""

    def event(
        title: str,
        category: str,
        days_ahead: int,
        hour: int,
        minute: int = 0,
        **extra,
    ) -> EventSeed:
        values: EventSeed = {
            "title": title,
            "category": category,
            "starts_at": _at(days_ahead, hour, minute),
            "price_type": "paid",
            "status": "scheduled",
            "published": True,
        }
        values.update(extra)
        return values

    def link(url: str, label: str, source: str, is_primary: bool = True) -> dict:
        return {
            "url": url,
            "label": label,
            "source": source,
            "is_primary": is_primary,
            "position": 0 if is_primary else 1,
        }

    return [
        (
            "Circolo Arci Trianon",
            event("Neapolis Jazz Night", "concert", 2, 21, price_min=15, price_max=25, lineup_text="Quintetto del Golfo, Marta Esposito Quartet"),
            [
                link("https://biglietti.example.com/neapolis-jazz-night", "Biglietti", "ticketone"),
                link("https://www.eventbrite.example.com/e/neapolis-jazz", "Altra fonte", "eventbrite", is_primary=False),
            ],
        ),
        (
            "Mergellina Open Air",
            event("Indie Waves Festival", "festival", 5, 18, 30, ends_at=_at(5, 23, 30), price_min=20, description="Quattro palchi lungo il lungomare."),
            [link("https://biglietti.example.com/indie-waves", "Biglietti", "ticketone")],
        ),
        (
            "Mergellina Open Air",
            event("Electro Bay Sunset", "dj", 1, 19, 30, price_min=10),
            [link("https://info.example.com/electro-bay", "Info", "info")],
        ),
        (
            "Auditorium Caserta Sound",
            event("Rock nella Reggia", "concert", 9, 21, price_min=18, lineup_text="Le Lanterne, Il Sottovento"),
            [link("https://biglietti.example.com/rock-nella-reggia", "Biglietti", "ticketone")],
        ),
        (
            "Salerno Jazz Hub",
            event("Salerno Summer Blues", "concert", 12, 21, price_type="free"),
            [link("https://info.example.com/salerno-blues", "Info", "info")],
        ),
        (
            "Vela Club Vomero",
            event("Vomero Acoustic Sessions", "concert", 3, 20, 30, price_type="free"),
            [],
        ),
        (
            "Eremo Benevento Live",
            event("Benevento Notte Folk", "concert", 7, 21, 30, price_min=12),
            [link("https://biglietti.example.com/notte-folk", "Biglietti", "ticketone")],
        ),
        (
            "Frusta Club Avellino",
            event("Avellino Rap Contest", "dj", 4, 22, price_min=8),
            [link("https://biglietti.example.com/rap-contest", "Biglietti", "ticketone")],
        ),
        (
            "Circolo Arci Trianon",
            event("Napoli Ska Explosion", "concert", 6, 21, price_min=15, status="sold_out"),
            [link("https://biglietti.example.com/ska-explosion", "Biglietti", "ticketone")],
        ),
        (
            "Docks Pozzuoli",
            event("Dark Wavelength Live", "concert", 10, 22, price_min=13, status="postponed"),
            [link("https://biglietti.example.com/dark-wavelength", "Biglietti", "ticketone")],
        ),
        (
            "Mergellina Open Air",
            event("Silent Disco Napoli", "dj", 15, 22, price_min=12, status="cancelled"),
            [],
        ),
        (
            "Vela Club Vomero",
            event("Vomero Christmas Sessions", "concert", 8, 20, 30, published=False),
            [],
        ),
    ]


def _upsert_venue(session: Session, values: VenueSeed) -> tuple[Venue, bool]:
    normalized = values["name"].lower()
    venue = session.execute(
        select(Venue).where(Venue.normalized_name == normalized)
    ).scalar_one_or_none()
    if venue is None:
        venue = Venue(**values, normalized_name=normalized, verification="verified")
        session.add(venue)
        session.flush()
        return venue, True
    for key, value in values.items():
        setattr(venue, key, value)
    return venue, False


def _upsert_event(session: Session, venue: Venue, values: EventSeed) -> tuple[Event, bool]:
    event = session.execute(
        select(Event).where(
            Event.venue_id == venue.id,
            Event.title == values["title"],
            Event.starts_at == values["starts_at"],
        )
    ).scalar_one_or_none()
    if event is None:
        event = Event(**values, venue_id=venue.id)
        session.add(event)
        session.flush()
        return event, True
    for key, value in values.items():
        setattr(event, key, value)
    return event, False


def _upsert_ticket_link(
    session: Session, event: Event, values: dict
) -> tuple[TicketLink, bool]:
    link = session.execute(
        select(TicketLink).where(
            TicketLink.event_id == event.id, TicketLink.url == values["url"]
        )
    ).scalar_one_or_none()
    if link is None:
        link = TicketLink(**values, event_id=event.id)
        session.add(link)
        session.flush()
        return link, True
    for key, value in values.items():
        setattr(link, key, value)
    return link, False


def _upsert_account(
    session: Session,
    email: str,
    password: str | None,
    *,
    is_admin: bool,
    default_password: str,
) -> bool:
    """Create a verified account, or refresh the password/role of an existing one.

    `password=None` keeps an existing account's password untouched.
    """
    user = session.execute(
        select(User).where(User.email == email.lower())
    ).scalar_one_or_none()
    if user is None:
        user = User(
            email=email.lower(),
            password_hash=hash_password(password or default_password),
            email_verified=True,
            is_admin=is_admin,
            is_consumer=not is_admin,
        )
        session.add(user)
        session.flush()
        return True
    user.email_verified = True
    if is_admin:
        user.is_admin = True
    if password is not None:
        user.password_hash = hash_password(password)
    return False


def run(
    admin_email: str = DEFAULT_ADMIN_EMAIL,
    admin_password: str | None = None,
    demo_email: str = DEFAULT_DEMO_EMAIL,
    demo_password: str | None = None,
) -> SeedStats:
    """Seed the database idempotently; safe to re-run."""
    if admin_password is None:
        logger.warning(
            "No admin password provided: defaulting to %r — change it before "
            "any deployment (events-seed --admin-password ...).",
            DEFAULT_ADMIN_PASSWORD,
        )
    if demo_password is None:
        logger.warning(
            "Demo consumer uses default password %r — fine for local demos, "
            "never in deployment.",
            DEFAULT_DEMO_PASSWORD,
        )

    engine = create_engine(get_settings().sync_database_url)
    venues_created = events_created = links_created = 0
    admin_created = demo_created = False
    try:
        with Session(engine) as session:
            admin_created = _upsert_account(
                session,
                admin_email,
                admin_password,
                is_admin=True,
                default_password=DEFAULT_ADMIN_PASSWORD,
            )
            demo_created = _upsert_account(
                session,
                demo_email,
                demo_password,
                is_admin=False,
                default_password=DEFAULT_DEMO_PASSWORD,
            )

            venues = {seed["name"]: _upsert_venue(session, seed) for seed in _venues()}
            venues_created = sum(created for _, created in venues.values())

            for venue_name, event_seed, links in _events():
                venue, _ = venues[venue_name]
                event, event_created = _upsert_event(session, venue, event_seed)
                events_created += int(event_created)
                for link_seed in links:
                    _, link_created = _upsert_ticket_link(session, event, link_seed)
                    links_created += int(link_created)

            session.commit()

            venue_total = len(session.execute(select(Venue.id)).scalars().all())
            event_total = len(session.execute(select(Event.id)).scalars().all())
    finally:
        engine.dispose()

    return SeedStats(
        admin_created=admin_created,
        demo_created=demo_created,
        venues_created=venues_created,
        events_created=events_created,
        ticket_links_created=links_created,
        venue_total=venue_total,
        event_total=event_total,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Seed the M1 Campania demo dataset (idempotent)."
    )
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL)
    parser.add_argument("--admin-password", default=None)
    parser.add_argument(
        "--demo-user-email",
        default=DEFAULT_DEMO_EMAIL,
        help="Verified consumer account used to demo save/follow.",
    )
    parser.add_argument("--demo-user-password", default=None)
    args = parser.parse_args(argv)

    stats = run(
        admin_email=args.admin_email,
        admin_password=args.admin_password,
        demo_email=args.demo_user_email,
        demo_password=args.demo_user_password,
    )
    print(
        f"Seed complete: admin {'created' if stats.admin_created else 'already present'}, "
        f"demo user {'created' if stats.demo_created else 'already present'}, "
        f"{stats.venues_created} new venues, {stats.events_created} new events, "
        f"{stats.ticket_links_created} new ticket links "
        f"(totals: {stats.venue_total} venues, {stats.event_total} events)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
