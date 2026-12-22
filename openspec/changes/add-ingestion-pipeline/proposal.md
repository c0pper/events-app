# Proposal

## Why

M1 ships only admin-seeded/manual data. M2 per `docs/IMPLEMENTATION-PLAN.md` adds periodic, idempotent ingestion from TicketOne, Eventbrite and manual submissions into Source Listings, merged into Canonical Events through a confidence-based publish gate and review queue (ADR 0003, 0005). The schema already reserves `source_listings` and `audit_logs`, and `services/worker` is an empty skeleton; the pipeline is needed so Campania event data can grow beyond hand seeding.

## What Changes

- **Worker service** (`services/worker`): database-backed ingestion run queue; scheduler triggers a run every 6 hours; an admin API endpoint queues an immediate "run now"; runs are processed by the worker with per-run and per-source status, counters and stored errors.
- **Schema additions**: ingestion run/error tables, review metadata on Source Listings (`review_reason`, `match_confidence`, `last_seen_at`), field-authority tracking on Canonical Events (which fields are owned by Venue Manager/admin data), and unique Ticket Link per event URL.
- **Source adapters**: a common fetch → raw payload → normalized record contract; TicketOne and Eventbrite adapters (gated by an access/terms spike; official API/feed preferred; respectful rate-limited fallback only when allowed); manual admin submissions run through the same normalization path.
- **Normalization**: Europe/Rome-correct start/end times, category, price, image reference, ticket/source URLs, venue name/address; missing venue coordinates geocoded via the existing Mapbox boundary, geocode failures flagged for review instead of dropping the record.
- **Dedupe and publish**: match Source Listings to Canonical Events by venue identity + start datetime + fuzzy title confidence; auto-merge and auto-publish only on high confidence and complete minimum fields; ambiguous or incomplete records go to the review queue; approved Venue Manager data wins conflicts, imported data fills gaps, all Ticket Links are kept with primary-link precedence; imported lifecycle changes update event status.
- **Admin ingestion API** under `/api/v1/admin/ingestion`: list runs/detail/errors, trigger run, list review queue, approve/reject/merge source listings, each recorded in the audit log.
- **Docs/tests**: fixture-driven adapter contract tests (offline), normalization/DST tests, dedupe fixture matrix, idempotency, publish gate, review actions, worker scheduling tests; worker and API READMEs, env vars.

## Capabilities

### New Capabilities
- `ingestion-scheduling`: scheduled and admin-triggered ingestion runs, idempotent raw payload storage, run status/counters/error reporting.
- `source-adapters`: per-source retrieval and normalization into Source Listings for TicketOne, Eventbrite and manual submissions, including geocoding and failure flagging.
- `event-deduplication`: matching Source Listings to Canonical Events with confidence, the auto-publish gate, merge/precedence rules, Ticket Link preservation and admin review outcomes.

### Modified Capabilities
None.

## Impact

- `services/worker` (new modules, CLI), `services/api` (admin ingestion router, models/migration 0004, shared normalization/dedupe package or import boundary, audit helper)
- `services/api/src/events_api/core/config.py`, `.env.example`, `services/worker/README.md`, `services/api/README.md`
- New tests in `services/worker/tests` and `services/api/tests`
- External prerequisites: TicketOne/Eventbrite API/feed credentials and terms (spike first); no mobile or web portal changes.
