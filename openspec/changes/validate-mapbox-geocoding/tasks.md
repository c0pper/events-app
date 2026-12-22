# Tasks

## 1. Bounding-box validation

- [ ] 1.1 Reject geocoding hits whose coordinates fall outside the Campania bounding box in `MapboxGeocoder.geocode`; verify a new unit test with a mocked out-of-region hit returns `None` and existing unit tests still pass (`uv run pytest tests/test_geocoding.py -q`).

## 2. Opt-in live geocoding check

- [ ] 2.1 Add a live test module with a sample fixture spanning all five provinces (street addresses, address without house number, Venue-name-only, POI) and expected coordinates; verify it skips cleanly without `MAPBOX_TOKEN` (`uv run pytest tests/test_geocoding_live.py -q`) and runs real requests when the token is set.
- [ ] 2.2 Encode the acceptance checks in the live test: at least 10 of 12 hits and street-address coordinate error within 2 km (haversine); verify the assertions fail on a deliberately wrong expected point during development.

## 3. Live validation run

- [ ] 3.1 Configure `MAPBOX_TOKEN` for `services/api`, run the live test and record per-address results (query, expected, actual, distance km, in-box, hit/miss) plus parameters used in `docs/spikes/mapbox-geocoding.md`; verify every sample has a row and the overall hit-rate/accuracy conclusion is stated.
- [ ] 3.2 If the sample misses the target, apply the tuning policy (query composition, `limit`, `types`), re-run until passing, and update the spike doc; verify unit tests and the live test both pass.
- [ ] 3.3 Exercise the Admin Venue flow live: create a Venue with a real address and no pin (coordinates populated) and one with an unresolvable address followed by a manual pin patch; verify both through the admin API responses.

## 4. Documentation and wrap-up

- [ ] 4.1 Document `MAPBOX_TOKEN` setup and the live-check command in `services/api/README.md` and `.env.example`; verify the documented command runs as written.
- [ ] 4.2 Update the Mapbox geocoding item in `.scratch/m1/map.md` with the spike outcome and commit reference; verify the file links the spike doc.
- [ ] 4.3 Run `uv run ruff check .` and `uv run pytest -q` in `services/api`; verify all tests pass with the live check skipped by default.
