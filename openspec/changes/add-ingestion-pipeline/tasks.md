# Tasks

## 1. Access spike and adapter contract

- [ ] 1.1 Investigate TicketOne and Eventbrite API/feed availability, credentials and terms for Campania event data; record per-source access mode, endpoints and limitations in `docs/spikes/ingestion-sources.md`; verify each source has an access-mode decision (official API / permitted fallback / disabled with reason).
- [ ] 1.2 Define the adapter protocol (`SourceAdapter`, `RawRecord`, `NormalizedListing`), registry and fixture contract test suite; verify a fixture adapter passes the contract test and that unknown/disabled sources are skipped safely.

## 2. Schema and run tracking

- [ ] 2.1 Create Alembic migration for `ingestion_runs`, `ingestion_run_errors`, `source_listings.review_reason/match_confidence/last_seen_at`, `events.field_authority` and the `ticket_links(event_id, url)` unique index; verify `alembic upgrade head` and downgrade one step run cleanly in tests.
- [ ] 2.2 Implement the run service: enqueue, claim (`FOR UPDATE SKIP LOCKED`), counters/status transitions, error recording, stale `running` recovery; verify unit/integration tests cover concurrent claim, counters and timeout recovery.
- [ ] 2.3 Implement the admin ingestion endpoints for runs (`POST /api/v1/admin/ingestion/runs`, `GET /runs`, `GET /runs/{id}`) with admin-role guard; verify API tests cover 202 queued, run detail counters/errors, and 401/403 rejections.

## 3. Adapters and normalization

- [ ] 3.1 Implement the shared normalization step (Europe/Rome timestamps incl. DST, price mapping, category, source/ticket URLs, missing-field reasons); verify unit tests cover DST boundaries, free/paid mapping and missing-field reasons.
- [ ] 3.2 Implement the TicketOne adapter per the spike outcome with recorded-payload fixture tests and env-based credentials/flag; verify contract and normalization tests pass offline.
- [ ] 3.3 Implement the Eventbrite adapter per the spike outcome with fixture tests and env config; verify contract and normalization tests pass offline.
- [ ] 3.4 Add the manual admin submission endpoint (and source `manual`) through the same normalization path; verify API tests create a Source Listing that enters dedupe/publish or review.
- [ ] 3.5 Add venue resolution and geocoding for listings without coordinates using the Mapbox boundary; verify tests cover venue match/link/create, successful coordinates and `geocode_failed` review flag.

## 4. Dedupe, publish gate and precedence

- [ ] 4.1 Implement title-similarity confidence and candidate selection over same-venue same-start Events with configurable thresholds; verify fixture matrix covers high/low/medium similarity and multiple-candidate ambiguity.
- [ ] 4.2 Implement the merge/publish engine: create/update Canonical Events and Ticket Links, set listing status/canonical_event_id, enforce the publish gate; verify tests for complete auto-publish, missing-field pending, ambiguous review, and idempotent reruns.
- [ ] 4.3 Implement field authority and precedence (import fills gaps only, manager/admin values win, manager status wins) and primary Ticket Link selection; verify tests for conflict cases and retained links.
- [ ] 4.4 Implement lifecycle updates from imported status changes; verify tests for cancellation hiding from the public list while detail shows the badge and manager-owned status remaining unchanged.
- [ ] 4.5 Implement review actions (approve, reject, merge into chosen event, create new from listing) and audit-log writes; verify API tests for each action and audit rows.

## 5. Worker daemon and scheduling

- [ ] 5.1 Implement `events-worker daemon`: 6-hour per-source enqueue with advisory-lock single-leader behaviour, queued-run polling and graceful shutdown; verify tests with an injected clock enqueue exactly once per period and process queued runs.
- [ ] 5.2 Implement `events-worker run --source <id|all>` one-off execution and document worker commands/env in `services/worker/README.md`; verify the documented command processes a fixture run in tests.
- [ ] 5.3 Verify idempotency and partial failure end-to-end: two runs over the same fixtures create no duplicates and a failing adapter records an error while the healthy source publishes.

## 6. Verification and wrap-up

- [ ] 6.1 Write an end-to-end integration test: fixture ingestion produces auto-published Events plus pending review items; admin approve/merge publishes them and they appear in the public events API; audit entries exist.
- [ ] 6.2 Document ingestion API endpoints, env variables for sources and thresholds in `services/api/README.md` and `.env.example`; verify names match settings.
- [ ] 6.3 Run `uv run ruff check .` and `uv run pytest -q` plus the worker test suite; verify all pass offline (no external network calls).
- [ ] 6.4 Update `docs/IMPLEMENTATION-PLAN.md`/`.scratch` M2 tracking with completed items and the remaining adapters/risks; verify the record matches shipped behaviour.
