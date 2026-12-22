# Design

## Context

`core/geocoding.py` implements `MapboxGeocoder` against Mapbox Search Geocoding v6 forward endpoint with `q = address, city, Campania, Italia`, `bbox=13.6,40.0,15.8,41.6`, `country=it`, `language=it`, `types=address,poi`, `limit=1`, a 5 s timeout, and returns `None` on missing token, HTTP error, malformed payload or no features. Admin Venue create/patch (`routers/admin.py`) call it when no manual pin is supplied and the Venue has no coordinates. Unit tests (`tests/test_geocoding.py`) use `httpx.MockTransport` only; `settings.mapbox_token` is empty locally and nothing validates the returned coordinates are inside Campania.

## Goals / Non-Goals

**Goals:**
- Evidence of real hit rate and coordinate accuracy on Campania addresses before hosting.
- Reject provider hits outside Campania defensively.
- A repeatable live check that stays out of default CI.

**Non-Goals:**
- Changing the geocoding provider or adding autocomplete UI.
- Bulk re-geocoding of seeded/imported Venues (M2 ingestion owns that path).
- Caching geocoding results.

## Decisions

- **Live check as an opt-in pytest module** (`tests/test_geocoding_live.py`): collects/skips unless `MAPBOX_TOKEN` is set in the environment, uses the production `MapboxGeocoder` class (same code path), and asserts aggregate metrics over a ~12-entry sample fixture: at least 10 of 12 hits, and street-address hits within 2 km (haversine) of the expected point. This exercises the real HTTP path instead of a one-off curl.
- **Sample design**: real Campania addresses spanning Napoli, Salerno, Caserta, Avellino and Benevento; mix of full street addresses, an address without house number, Venue-name-only POIs (e.g. an auditorium), and a comma-heavy name. Expected coordinates are the known Venue locations; tolerance 2 km absorbs Mapbox house-number/entrance offsets.
- **Bounding-box validation in `MapboxGeocoder.geocode`**: parse the bbox into min/max lon/lat constants and return `None` when a hit falls outside; unit test with `httpx.MockTransport` returning a point outside Campania. Rationale: `bbox` is a request preference, not a guarantee on every provider response.
- **Tuning policy if the sample fails**: try request changes in order — drop the redundant "Italia" suffix from `q` while keeping `country=it` (long queries dilute terms), then widen `limit` to 3 and pick the first in-box hit, then adjust `types`. Any change must keep existing unit tests green and the sample at/above target; residual misses are documented with the manual-pin workaround rather than hidden.
- **Record results in `docs/spikes/mapbox-geocoding.md`**: one table row per sample (query, expected, actual, distance km, in-box, hit/miss), plus the chosen parameters and conclusion. This is the durable evidence for the plan's risk #2.

## Risks / Trade-offs

- [Sample addresses may not represent real user data] → include diverse address shapes across all five provinces and record the sample for repeatability.
- [Mapbox house-number inaccuracy exceeds tolerance] → 2 km tolerance targets city/street placement; results note when only city-level accuracy was achieved.
- [Token limits or costs during repeated live runs] → live test stays opt-in; ~12 requests per run is negligible.
- [Adding the bbox check could reject a legitimate border venue] → bounding box already used in every request; venues outside Campania are out of product scope.
