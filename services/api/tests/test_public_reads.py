"""Anonymous public reads: event list, detail, ticket links, click aggregates."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest


async def test_anonymous_list_returns_published_events(client, api, domain):
    venue = await domain.venue()
    event = await domain.event(venue)
    link = await domain.ticket_link(event)

    response = await client.get(f"{api}/events")
    assert response.status_code == 200, response.text
    body = response.json()
    assert [item["id"] for item in body] == [str(event.id)]

    item = body[0]
    assert item["title"] == "Serata Indie"
    assert item["category"] == "concert"
    assert item["price_type"] == "paid"
    assert item["status"] == "scheduled"
    assert item["starts_at"].startswith("2026-12-31T21:00:00")
    assert item["venue"]["name"] == "Circolo Arci Neon"
    assert item["venue"]["city"] == "Napoli"
    assert item["venue"]["latitude"] == pytest.approx(40.8399, abs=1e-4)
    assert item["venue"]["longitude"] == pytest.approx(14.2531, abs=1e-4)
    assert [link_item["url"] for link_item in item["ticket_links"]] == [link.url]


async def test_list_excludes_unpublished_and_unscheduled_events(client, api, domain):
    venue = await domain.venue()
    await domain.event(venue)  # published + scheduled: visible
    await domain.event(venue, published=False, title="Bozza")
    await domain.event(venue, status="cancelled", title="Cancellato")

    response = await client.get(f"{api}/events")
    titles = [item["title"] for item in response.json()]
    assert titles == ["Serata Indie"]


async def test_city_and_free_filters(client, api, domain):
    napoli = await domain.venue()
    salerno = await domain.venue(name="Officina 99", city="Salerno", province="SA")
    paid = await domain.event(napoli)
    free = await domain.event(salerno, title="Jam gratuita", price_type="free")

    response = await client.get(f"{api}/events", params={"city": "salerno"})
    assert [item["id"] for item in response.json()] == [str(free.id)]

    response = await client.get(f"{api}/events", params={"free_only": "true"})
    assert [item["id"] for item in response.json()] == [str(free.id)]
    assert str(paid.id) not in [item["id"] for item in response.json()]

    response = await client.get(f"{api}/events", params={"category": "concert"})
    assert {item["id"] for item in response.json()} == {str(paid.id), str(free.id)}


async def test_date_window_filter(client, api, domain):
    venue = await domain.venue()
    starts = datetime(2026, 12, 31, 21, 0, tzinfo=UTC)
    in_window = await domain.event(venue, starts_at=starts)
    out_window = await domain.event(
        venue, title="Fuori finestra", starts_at=starts + timedelta(days=30)
    )

    response = await client.get(
        f"{api}/events",
        params={"from": "2026-12-01T00:00:00Z", "to": "2027-01-15T00:00:00Z"},
    )
    assert [item["id"] for item in response.json()] == [str(in_window.id)]
    assert str(out_window.id) not in [item["id"] for item in response.json()]


async def test_event_detail_and_unknown_event(client, api, domain):
    venue = await domain.venue()
    event = await domain.event(venue, lineup_text="Lineup: Gli Indie")
    link = await domain.ticket_link(event)

    response = await client.get(f"{api}/events/{event.id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["lineup_text"] == "Lineup: Gli Indie"
    assert [item["url"] for item in body["ticket_links"]] == [link.url]
    assert body["ticket_links"][0]["is_primary"] is True

    response = await client.get(f"{api}/events/{uuid4()}")
    assert response.status_code == 404


async def test_outbound_click_aggregate_is_anonymous_and_monotonic(
    client, api, domain
):
    venue = await domain.venue()
    event = await domain.event(venue)
    link = await domain.ticket_link(event)

    first = await client.post(f"{api}/events/{link.id}/click")
    assert first.status_code == 200
    assert first.json() == {"click_count": 1}

    second = await client.post(f"{api}/events/{link.id}/click")
    assert second.json() == {"click_count": 2}

    response = await client.post(f"{api}/events/{uuid4()}/click")
    assert response.status_code == 404
