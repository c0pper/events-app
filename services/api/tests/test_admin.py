"""M1 admin write endpoints: venues, events, ticket links, geocoding."""

from uuid import uuid4

import pytest


def _venue_payload(**overrides) -> dict:
    payload = {
        "name": "Nuovo Teatro",
        "address": "Via Nuova 10",
        "city": "Napoli",
        "province": "NA",
    }
    payload.update(overrides)
    return payload


def _event_payload(venue_id, **overrides) -> dict:
    payload = {
        "venue_id": str(venue_id),
        "title": "Concerto di prova",
        "category": "concert",
        "starts_at": "2027-01-15T21:00:00Z",
        "price_type": "paid",
        "price_min": 12,
        "price_max": 18,
    }
    payload.update(overrides)
    return payload


# --- Access control -----------------------------------------------------------


async def test_admin_endpoints_require_authentication(client, api):
    cases = [
        ("post", f"{api}/admin/venues", {}),
        ("patch", f"{api}/admin/venues/{uuid4()}", {}),
        ("post", f"{api}/admin/events", {}),
        ("patch", f"{api}/admin/events/{uuid4()}", {}),
        ("post", f"{api}/admin/events/{uuid4()}/ticket-links", {}),
        ("delete", f"{api}/admin/events/{uuid4()}/ticket-links/{uuid4()}", None),
    ]
    for method, path, json_body in cases:
        kwargs = {} if json_body is None else {"json": json_body}
        response = await getattr(client, method)(path, **kwargs)
        assert response.status_code == 401, (method, path, response.text)


async def test_admin_endpoints_reject_consumers(client, api, register_and_verify):
    tokens = await register_and_verify()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    response = await client.post(
        f"{api}/admin/venues", json=_venue_payload(), headers=headers
    )
    assert response.status_code == 403


# --- Venues --------------------------------------------------------------------


async def test_create_venue_with_manual_pin_skips_geocoding(
    client, api, admin_headers, geocoder
):
    payload = _venue_payload(latitude=40.8518, longitude=14.2681)
    response = await client.post(
        f"{api}/admin/venues", json=payload, headers=admin_headers
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["name"] == "Nuovo Teatro"
    assert body["verification"] == "verified"
    assert body["latitude"] == pytest.approx(40.8518)
    assert body["longitude"] == pytest.approx(14.2681)
    assert geocoder.calls == []


async def test_create_venue_geocodes_address_when_pin_missing(
    client, api, admin_headers, geocoder
):
    response = await client.post(
        f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
    )
    assert response.status_code == 201, response.text
    assert response.json()["latitude"] == pytest.approx(40.8120)
    assert response.json()["longitude"] == pytest.approx(14.3520)
    assert geocoder.calls == [("Via Nuova 10", "Napoli")]


async def test_create_venue_without_geocode_result_has_no_location(
    client, api, admin_headers, geocoder
):
    geocoder.result = None
    response = await client.post(
        f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
    )
    assert response.status_code == 201
    assert response.json()["latitude"] is None
    assert response.json()["longitude"] is None


async def test_create_venue_rejects_half_coordinates(client, api, admin_headers):
    response = await client.post(
        f"{api}/admin/venues",
        json=_venue_payload(latitude=40.8518),
        headers=admin_headers,
    )
    assert response.status_code == 422


async def test_update_venue_manual_pin_overrides_geocoding(
    client, api, admin_headers, geocoder
):
    created = await client.post(
        f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
    )
    venue_id = created.json()["id"]

    response = await client.patch(
        f"{api}/admin/venues/{venue_id}",
        json={"latitude": 41.1717, "longitude": 14.3340},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["latitude"] == pytest.approx(41.1717)
    assert response.json()["longitude"] == pytest.approx(14.3340)
    # manual pin: one geocode call only, from the initial create
    assert len(geocoder.calls) == 1


async def test_update_venue_regeocodes_only_when_pin_missing(
    client, api, admin_headers, geocoder
):
    geocoder.result = None
    created = await client.post(
        f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
    )
    venue_id = created.json()["id"]
    assert len(geocoder.calls) == 1  # failed attempt on create

    response = await client.patch(
        f"{api}/admin/venues/{venue_id}",
        json={"address": "Via Riveduta 3"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert len(geocoder.calls) == 2  # address changed and no pin yet

    # once a pin exists, address edits do not trigger another lookup
    geocoder.result = None  # keep failing so a pin would only come manually
    await client.patch(
        f"{api}/admin/venues/{venue_id}",
        json={"latitude": 40.9, "longitude": 14.1},
        headers=admin_headers,
    )
    await client.patch(
        f"{api}/admin/venues/{venue_id}",
        json={"address": "Via Nuovissima 99"},
        headers=admin_headers,
    )
    assert len(geocoder.calls) == 2


async def test_update_unknown_venue_returns_404(client, api, admin_headers):
    response = await client.patch(
        f"{api}/admin/venues/{uuid4()}", json={"name": "X"}, headers=admin_headers
    )
    assert response.status_code == 404


# --- Events --------------------------------------------------------------------


async def test_create_event_requires_existing_venue(client, api, admin_headers):
    response = await client.post(
        f"{api}/admin/events",
        json=_event_payload(uuid4()),
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_event_lifecycle_from_draft_to_public(
    client, api, admin_headers, geocoder
):
    venue = (
        await client.post(
            f"{api}/admin/venues",
            json=_venue_payload(latitude=40.8518, longitude=14.2681),
            headers=admin_headers,
        )
    ).json()

    response = await client.post(
        f"{api}/admin/events",
        json=_event_payload(venue["id"]),
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    event = response.json()
    assert event["published"] is False
    assert event["status"] == "scheduled"
    assert event["venue"]["name"] == "Nuovo Teatro"

    # drafts stay invisible to the public API
    public = await client.get(f"{api}/events")
    assert event["id"] not in [item["id"] for item in public.json()]

    # publish, then it is listed
    response = await client.patch(
        f"{api}/admin/events/{event['id']}",
        json={"published": True},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["published"] is True

    public = await client.get(f"{api}/events")
    assert event["id"] in [item["id"] for item in public.json()]

    # status changes remove it from the default list but keep the detail badge
    response = await client.patch(
        f"{api}/admin/events/{event['id']}",
        json={"status": "sold_out"},
        headers=admin_headers,
    )
    assert response.json()["status"] == "sold_out"

    public = await client.get(f"{api}/events")
    assert event["id"] not in [item["id"] for item in public.json()]
    detail = await client.get(f"{api}/events/{event['id']}")
    assert detail.status_code == 200
    assert detail.json()["status"] == "sold_out"


async def test_event_update_changes_fields(client, api, admin_headers):
    venue = (
        await client.post(
            f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
        )
    ).json()
    event = (
        await client.post(
            f"{api}/admin/events",
            json=_event_payload(venue["id"], title="Originale"),
            headers=admin_headers,
        )
    ).json()

    response = await client.patch(
        f"{api}/admin/events/{event['id']}",
        json={
            "title": "Rinominato",
            "price_min": 20,
            "lineup_text": "Nuovo lineup",
        },
        headers=admin_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Rinominato"
    assert body["price_min"] == "20.00"
    assert body["lineup_text"] == "Nuovo lineup"
    assert body["category"] == "concert"  # untouched


async def test_naive_datetimes_are_interpreted_as_rome(client, api, admin_headers):
    venue = (
        await client.post(
            f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
        )
    ).json()
    response = await client.post(
        f"{api}/admin/events",
        json=_event_payload(venue["id"], starts_at="2027-01-15T21:00:00"),
        headers=admin_headers,
    )
    assert response.status_code == 201
    # naive times are read as Europe/Rome: 21:00 CET is serialized as 20:00Z
    assert response.json()["starts_at"] == "2027-01-15T20:00:00Z"


async def test_update_unknown_event_returns_404(client, api, admin_headers):
    response = await client.patch(
        f"{api}/admin/events/{uuid4()}", json={"title": "X"}, headers=admin_headers
    )
    assert response.status_code == 404


# --- Ticket links --------------------------------------------------------------


async def test_ticket_link_lifecycle_and_primary_switch(client, api, admin_headers):
    venue = (
        await client.post(
            f"{api}/admin/venues", json=_venue_payload(), headers=admin_headers
        )
    ).json()
    event = (
        await client.post(
            f"{api}/admin/events",
            json=_event_payload(venue["id"], published=True),
            headers=admin_headers,
        )
    ).json()

    first = await client.post(
        f"{api}/admin/events/{event['id']}/ticket-links",
        json={"url": "https://biglietti.example.com/a", "label": "Biglietti", "source": "ticketone", "is_primary": True},
        headers=admin_headers,
    )
    assert first.status_code == 201, first.text
    assert first.json()["is_primary"] is True

    second = await client.post(
        f"{api}/admin/events/{event['id']}/ticket-links",
        json={"url": "https://www.eventbrite.example.com/e/b", "label": "Altra fonte", "source": "eventbrite", "is_primary": True},
        headers=admin_headers,
    )
    assert second.status_code == 201

    detail = await client.get(f"{api}/events/{event['id']}")
    links = detail.json()["ticket_links"]
    assert len(links) == 2
    primaries = [link for link in links if link["is_primary"]]
    assert [link["url"] for link in primaries] == [second.json()["url"]]

    response = await client.delete(
        f"{api}/admin/events/{event['id']}/ticket-links/{second.json()['id']}",
        headers=admin_headers,
    )
    assert response.status_code == 204
    response = await client.delete(
        f"{api}/admin/events/{event['id']}/ticket-links/{second.json()['id']}",
        headers=admin_headers,
    )
    assert response.status_code == 404

    detail = await client.get(f"{api}/events/{event['id']}")
    assert [link["url"] for link in detail.json()["ticket_links"]] == [first.json()["url"]]


async def test_ticket_link_requires_existing_event(client, api, admin_headers):
    response = await client.post(
        f"{api}/admin/events/{uuid4()}/ticket-links",
        json={"url": "https://biglietti.example.com/x"},
        headers=admin_headers,
    )
    assert response.status_code == 404
