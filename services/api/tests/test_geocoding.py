"""Unit tests for the Mapbox geocoder client (no network access)."""

import httpx

from events_api.core.geocoding import Coordinates, MapboxGeocoder

TOKEN = "test-mapbox-token"
HIT = {"features": [{"geometry": {"coordinates": [14.2681, 40.8518]}}]}


def _geocoder(handler) -> tuple[MapboxGeocoder, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    return MapboxGeocoder(TOKEN, transport=httpx.MockTransport(record)), requests


async def test_geocode_returns_coordinates_in_geojson_order():
    geocoder, requests = _geocoder(lambda request: httpx.Response(200, json=HIT))
    coords = await geocoder.geocode("Via Toledo 1", "Napoli")
    assert coords == Coordinates(longitude=14.2681, latitude=40.8518)

    assert len(requests) == 1
    params = requests[0].url.params
    assert params["q"] == "Via Toledo 1, Napoli, Campania, Italia"
    assert params["access_token"] == TOKEN
    assert params["country"] == "it"
    assert params["language"] == "it"
    assert params["limit"] == "1"
    assert params["bbox"]


async def test_geocode_without_city_uses_address_only():
    geocoder, requests = _geocoder(lambda request: httpx.Response(200, json=HIT))
    await geocoder.geocode("Viale Ellittico 30")
    assert requests[0].url.params["q"] == "Viale Ellittico 30, Campania, Italia"


async def test_geocode_without_token_never_calls_mapbox():
    called = []

    def handler(request: httpx.Request) -> httpx.Response:
        called.append(request)
        return httpx.Response(200, json=HIT)

    geocoder = MapboxGeocoder("", transport=httpx.MockTransport(handler))
    assert await geocoder.geocode("Via Toledo 1", "Napoli") is None
    assert called == []


async def test_geocode_handles_empty_results():
    geocoder, _ = _geocoder(lambda request: httpx.Response(200, json={"features": []}))
    assert await geocoder.geocode("Via Imaginaria 99", "Napoli") is None


async def test_geocode_handles_server_errors():
    geocoder, _ = _geocoder(lambda request: httpx.Response(500, json={}))
    assert await geocoder.geocode("Via Toledo 1", "Napoli") is None


async def test_geocode_handles_malformed_payloads():
    for payload in (
        {},
        {"features": []},
        {"features": [{}]},
        {"features": [{"geometry": {}}]},
        {"features": [{"geometry": {"coordinates": [14.2]}}]},
    ):
        geocoder, _ = _geocoder(lambda request, p=payload: httpx.Response(200, json=p))
        assert await geocoder.geocode("Via Toledo 1", "Napoli") is None


async def test_geocode_handles_network_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    geocoder = MapboxGeocoder(TOKEN, transport=httpx.MockTransport(handler))
    assert await geocoder.geocode("Via Toledo 1", "Napoli") is None


def test_coordinates_dataclass_is_comparable():
    assert Coordinates(longitude=1.0, latitude=2.0) == Coordinates(
        longitude=1.0, latitude=2.0
    )
