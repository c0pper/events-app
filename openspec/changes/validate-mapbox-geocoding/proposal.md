# Proposal

## Why

Admin Venue writes rely on Mapbox forward geocoding whenever no manual pin is supplied, but the geocoder has only ever run against mocked HTTP: the API has no `MAPBOX_TOKEN` configured and no real Campania address has been checked. "Mapbox geocoding quality for Italian addresses/comuni" is a named risk in `docs/IMPLEMENTATION-PLAN.md` and should be retired before hosting M1 (ADR 0010).

## What Changes

- Add an opt-in live geocoding check (gated on `MAPBOX_TOKEN`) that runs a representative Campania sample through the real `MapboxGeocoder`: all five provinces, street addresses, Venue-name-only, address without house number, known POIs.
- Add defensive validation that returned coordinates fall inside the Campania bounding box; out-of-box hits are treated as misses.
- Run the live sample, record per-address outcomes (hit/miss, expected vs actual, distance) and conclusions in `docs/spikes/mapbox-geocoding.md`.
- Tune the geocoder request (query composition, `types`, bbox) only if the sample misses the accuracy target; manual pin override remains the fallback.
- Document `MAPBOX_TOKEN` setup and the live-check command in `services/api/README.md`.

## Capabilities

### New Capabilities
- `venue-geocoding`: resolving a Venue address to latitude/longitude through Mapbox within Campania, manual pin precedence, and graceful handling of misses and failures.

### Modified Capabilities
None.

## Impact

- `services/api/src/events_api/core/geocoding.py` (bbox validation, tuning only if needed)
- `services/api/tests/test_geocoding.py`, new opt-in live test module
- `services/api/README.md`, new `docs/spikes/mapbox-geocoding.md`
- No mobile or schema changes.
