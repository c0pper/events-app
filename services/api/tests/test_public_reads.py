"""Anonymous public reads: event list, detail, ticket links, click aggregates."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from geoalchemy2 import WKTElement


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


# --- Text search ---------------------------------------------------------------


async def test_text_search_matches_title_venue_city_lineup_and_category(
    client, api, domain
):
    venue = await domain.venue()
    other = await domain.venue(name="Officina 99", city="Salerno", province="SA")
    await domain.event(venue, lineup_text="Lineup: Gli Indie del Golfo")
    await domain.event(other, title="Notte Salernitana", category="dj")
    await domain.event(venue, title="Bozza indie", published=False)

    for term, expected_titles in [
        ("indie", {"Serata Indie"}),  # title / lineup text
        ("neon", {"Serata Indie"}),  # venue name
        ("salernitana", {"Notte Salernitana"}),  # title, and city via other events
        ("salerno", {"Notte Salernitana"}),  # venue city
        ("DJ", {"Notte Salernitana"}),  # category, case-insensitive
        ("golfo", {"Serata Indie"}),  # lineup text
    ]:
        response = await client.get(f"{api}/events", params={"q": term})
        assert {item["title"] for item in response.json()} == expected_titles, term

    # unpublished rows never match
    response = await client.get(f"{api}/events", params={"q": "bozza"})
    assert response.json() == []


# --- Geo radius / province / nearest sort ---------------------------------------


async def test_geo_radius_filters_events(client, api, domain):
    # ~2km from the Naples test center
    near = await domain.venue()
    # ~45km from the Naples test center
    far = await domain.venue(
        name="Lungomare Salerno",
        city="Salerno",
        province="SA",
        location=WKTElement("POINT(14.7602 40.6744)", srid=4326),
    )
    no_pin = await domain.venue(name="Senza Pin", location=None)
    await domain.event(near)
    await domain.event(far, title="Serata Salernitana")
    await domain.event(no_pin, title="Serata senza mappa")

    center = {"latitude": 40.8518, "longitude": 14.2681}

    response = await client.get(f"{api}/events", params={**center, "radius_km": 5})
    assert {item["title"] for item in response.json()} == {"Serata Indie"}

    response = await client.get(f"{api}/events", params={**center, "radius_km": 50})
    titles = {item["title"] for item in response.json()}
    assert "Serata Salernitana" in titles
    # events without venue coordinates are excluded when a radius is active
    assert "Serata senza mappa" not in titles

    # a center without radius is harmless: unpinned events stay visible
    response = await client.get(f"{api}/events", params=center)
    assert "Serata senza mappa" in {item["title"] for item in response.json()}

    # without geo params the unpinned event is visible as well
    response = await client.get(f"{api}/events")
    assert "Serata senza mappa" in {item["title"] for item in response.json()}


async def test_nearest_sort_orders_by_distance(client, api, domain):
    near = await domain.venue()  # ~2km from the center
    far = await domain.venue(
        name="Eremo Fruscia",
        city="Avellino",
        location=WKTElement("POINT(14.7602 40.6744)", srid=4326),
    )
    # the far event starts earlier: soonest puts it first, nearest puts it last
    far_event = await domain.event(
        far, title="Lontano Presto", starts_at=datetime(2026, 12, 30, 20, 0, tzinfo=UTC)
    )
    near_event = await domain.event(near)

    center = {"latitude": 40.8518, "longitude": 14.2681}

    response = await client.get(f"{api}/events", params=center)
    assert [item["id"] for item in response.json()] == [str(far_event.id), str(near_event.id)]

    response = await client.get(
        f"{api}/events", params={**center, "sort": "nearest"}
    )
    assert [item["id"] for item in response.json()] == [str(near_event.id), str(far_event.id)]


async def test_nearest_and_radius_require_coordinates(client, api, domain):
    response = await client.get(f"{api}/events", params={"sort": "nearest"})
    assert response.status_code == 422

    response = await client.get(f"{api}/events", params={"radius_km": 25})
    assert response.status_code == 422


async def test_province_filter_is_case_insensitive(client, api, domain):
    napoli = await domain.venue()  # NA
    salerno = await domain.venue(
        name="Officina 99",
        city="Salerno",
        province="SA",
        location=WKTElement("POINT(14.7602 40.6744)", srid=4326),
    )
    napoli_event = await domain.event(napoli)
    salerno_event = await domain.event(salerno, title="Serata Salernitana")

    response = await client.get(f"{api}/events", params={"province": "sa"})
    assert [item["id"] for item in response.json()] == [str(salerno_event.id)]

    response = await client.get(f"{api}/events", params={"province": "NA"})
    assert [item["id"] for item in response.json()] == [str(napoli_event.id)]
