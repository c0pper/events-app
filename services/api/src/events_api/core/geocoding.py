"""Venue geocoding boundary.

Callers resolve coordinates explicitly through the ``Geocoder`` protocol.
``MapboxGeocoder`` talks to the Mapbox Search Geocoding v6 API and returns
``None`` on any failure (missing token, network error, empty result), so
callers can fall back to a manual pin.
"""

from dataclasses import dataclass
from logging import getLogger
from typing import Protocol

import httpx

from events_api.core.config import get_settings

logger = getLogger(__name__)

# Rough bounding box of Campania (lon/lat): keeps Mapbox hits inside the region.
CAMPANIA_BBOX = "13.6,40.0,15.8,41.6"
MAPBOX_FORWARD_URL = "https://api.mapbox.com/search/geocode/v6/forward"
REQUEST_TIMEOUT = 5.0


@dataclass(frozen=True)
class Coordinates:
    longitude: float
    latitude: float


class Geocoder(Protocol):
    async def geocode(self, address: str, city: str | None = None) -> Coordinates | None: ...


class MapboxGeocoder:
    """Forward geocoding restricted to Campania; never raises for lookup misses."""

    def __init__(self, token: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._token = token
        self._transport = transport

    async def geocode(self, address: str, city: str | None = None) -> Coordinates | None:
        if not self._token:
            return None
        query = ", ".join(part for part in (address, city, "Campania", "Italia") if part)
        params = {
            "q": query,
            "access_token": self._token,
            "limit": "1",
            "country": "it",
            "language": "it",
            "types": "address,poi",
            "bbox": CAMPANIA_BBOX,
        }
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, transport=self._transport) as client:
                response = await client.get(MAPBOX_FORWARD_URL, params=params)
        except httpx.HTTPError:
            logger.warning("Mapbox geocoding request failed for query")
            return None
        if response.status_code != 200:
            logger.warning("Mapbox geocoding returned HTTP %s", response.status_code)
            return None

        features = response.json().get("features") or []
        if not features:
            return None
        point = features[0].get("geometry", {}).get("coordinates") or []
        if len(point) != 2:
            return None
        # GeoJSON order is [longitude, latitude].
        return Coordinates(longitude=float(point[0]), latitude=float(point[1]))


geocoder = MapboxGeocoder(get_settings().mapbox_token)


def get_geocoder() -> Geocoder:
    return geocoder
