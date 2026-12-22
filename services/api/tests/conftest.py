"""Shared fixtures for API integration tests.

The suite runs against a real Postgres + PostGIS instance (see
``infra/docker-compose.yml``) using a throwaway database (``events_api_test``)
that is dropped, recreated and migrated to head once per test session. Each
test then gets a fresh engine and a truncated schema, so tests stay isolated
and never touch the development database.
"""

import os
import time
from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from alembic.config import Config as AlembicConfig
from geoalchemy2 import WKTElement
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from alembic import command as alembic_command

# --- Test environment ---------------------------------------------------------
# The app resolves settings and builds its engine at import time, so point
# every module at the throwaway test database *before* importing events_api.
# Real environment variables take precedence over any .env file.

TEST_DB_NAME = "events_api_test"
_DEFAULT_SYNC_URL = "postgresql+psycopg://events:events@localhost:5432/events"
_sync_url = make_url(os.environ.get("SYNC_DATABASE_URL", _DEFAULT_SYNC_URL))
test_sync_url = _sync_url.set(database=TEST_DB_NAME)
test_async_url = test_sync_url.set(drivername="postgresql+asyncpg")


def render(url) -> str:
    """str(URL) masks the password as ``***``; engines need the real value."""
    return url.render_as_string(hide_password=False)


os.environ["DATABASE_URL"] = render(test_async_url)
os.environ["SYNC_DATABASE_URL"] = render(test_sync_url)
os.environ["ENVIRONMENT"] = "local"
os.environ["SECRET_KEY"] = "test-secret-key-with-more-than-32-bytes!!"
os.environ["ALLOW_UNVERIFIED_PROVIDER_TOKENS"] = "true"

from events_api.app import app
from events_api.core.auth import access_token, get_email_sender
from events_api.core.config import get_settings
from events_api.core.geocoding import Coordinates, get_geocoder
from events_api.db.session import get_db
from events_api.models.event import Event, TicketLink
from events_api.models.user import User
from events_api.models.venue import Venue

API_DIR = Path(__file__).resolve().parents[1]

TABLES = (
    "audit_logs, auth_providers, events, followed_venues, "
    "outbound_click_aggregates, saved_events, source_listings, "
    "ticket_links, users, venues"
)


def _connect_with_retry(url: str, attempts: int = 30, delay: float = 1.0):
    engine = create_engine(url, isolation_level="AUTOCOMMIT")
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            with engine.connect():
                return engine
        except OperationalError as exc:
            last_error = exc
            time.sleep(delay)
    pytest.exit(
        f"Could not reach Postgres ({url}): {last_error}\n"
        "Start the local stack first:  docker compose -f infra/docker-compose.yml up -d db",
        returncode=1,
    )


@pytest.fixture(scope="session")
def test_database() -> dict[str, str]:
    """Recreate the throwaway test database and run migrations to head."""
    engine = _connect_with_retry(render(_sync_url.set(database="postgres")))
    with engine.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    engine.dispose()

    config = AlembicConfig(str(API_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", render(test_sync_url))
    alembic_command.upgrade(config, "head")
    return {"sync": render(test_sync_url), "async": render(test_async_url)}


@pytest.fixture
async def engine(test_database: dict[str, str]):
    engine = create_async_engine(test_database["async"])
    async with engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE TABLE {TABLES} RESTART IDENTITY CASCADE"))
    yield engine
    await engine.dispose()


@pytest.fixture
async def db(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


class CaptureEmailSender:
    """Email transport that records tokens instead of sending mail."""

    def __init__(self) -> None:
        self.verification: dict[str, str] = {}
        self.resets: dict[str, str] = {}

    async def send_verification_email(self, email: str, token: str) -> None:
        self.verification[email.lower()] = token

    async def send_password_reset_email(self, email: str, token: str) -> None:
        self.resets[email.lower()] = token


@pytest.fixture
def email_capture() -> CaptureEmailSender:
    return CaptureEmailSender()


class FakeGeocoder:
    """Records calls and returns a settable (or absent) result."""

    def __init__(self) -> None:
        self.result: Coordinates | None = Coordinates(longitude=14.3520, latitude=40.8120)
        self.calls: list[tuple[str, str | None]] = []

    async def geocode(self, address: str, city: str | None = None) -> Coordinates | None:
        self.calls.append((address, city))
        return self.result


@pytest.fixture
def geocoder() -> FakeGeocoder:
    return FakeGeocoder()


@pytest.fixture
async def client(db, email_capture: CaptureEmailSender, geocoder: FakeGeocoder):
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_email_sender] = lambda: email_capture
    app.dependency_overrides[get_geocoder] = lambda: geocoder
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            yield http
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def api() -> str:
    return get_settings().api_prefix


@pytest.fixture
async def admin_user(db) -> User:
    async with db() as session:
        user = User(
            email="admin@example.com",
            email_verified=True,
            is_admin=True,
            is_consumer=False,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
def admin_headers(admin_user: User) -> dict[str, str]:
    return bearer(access_token(admin_user))


@pytest.fixture
def register_and_verify(
    client: httpx.AsyncClient,
    email_capture: CaptureEmailSender,
    api: str,
) -> Callable[..., Awaitable[dict[str, str]]]:
    """Sign up, verify the email and return the resulting token pair."""

    async def _register(
        email: str = "utente@example.com", password: str = "password123"
    ) -> dict[str, str]:
        response = await client.post(
            f"{api}/auth/signup", json={"email": email, "password": password}
        )
        assert response.status_code == 201, response.text
        token = email_capture.verification[email.lower()]
        response = await client.post(f"{api}/auth/verify-email", json={"token": token})
        assert response.status_code == 200, response.text
        return response.json()

    return _register


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class DomainFactory:
    """Creates small venue/event/ticket-link rows for arrange steps."""

    def __init__(self, db: async_sessionmaker[AsyncSession]) -> None:
        self._db = db

    async def venue(self, **overrides) -> Venue:
        values = {
            "name": "Circolo Arci Neon",
            "normalized_name": "circolo arci neon",
            "address": "Via Toledo 1",
            "city": "Napoli",
            "province": "NA",
            "location": WKTElement("POINT(14.2531 40.8399)", srid=4326),
        }
        values.update(overrides)
        venue = Venue(**values)
        async with self._db() as session:
            session.add(venue)
            await session.commit()
            await session.refresh(venue)
        return venue

    async def event(self, venue: Venue, **overrides) -> Event:
        values = {
            "title": "Serata Indie",
            "category": "concert",
            "starts_at": datetime(2026, 12, 31, 21, 0, tzinfo=UTC),
            "price_type": "paid",
            "price_min": 10,
            "status": "scheduled",
            "published": True,
        }
        values.update(overrides)
        event = Event(venue_id=venue.id, **values)
        async with self._db() as session:
            session.add(event)
            await session.commit()
            await session.refresh(event)
        return event

    async def ticket_link(self, event: Event, **overrides) -> TicketLink:
        values = {
            "url": "https://biglietti.example.com/serata-indie",
            "label": "Biglietti",
            "is_primary": True,
            "position": 0,
        }
        values.update(overrides)
        link = TicketLink(event_id=event.id, **values)
        async with self._db() as session:
            session.add(link)
            await session.commit()
            await session.refresh(link)
        return link


@pytest.fixture
def domain(db) -> DomainFactory:
    return DomainFactory(db)
