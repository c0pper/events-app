# Implementation Plan (v1)

This plan turns `docs/PRODUCT-SPEC.md` into buildable milestones. It preserves the confirmed scope: full vision (consumer discovery + venue portal + ingestion) with de-risked delivery order.

## Guiding constraints (from ADRs/spec)
- Mobile-first consumer app: React Native (Expo, TypeScript).
- Separate React web portal (TypeScript) for venue managers + admin.
- Backend: Python API + job/queue worker.
- Data: Postgres + PostGIS; object storage MinIO (S3-compatible).
- Maps/geocoding: Mapbox.
- Campania/Italy, Italian-only UI, EUR/24h formats, Europe/Rome timezone.
- Minimal privacy: no ad pixels/3rd-party analytics SDK; only anonymous aggregate outbound-click counts in own DB.
- Dedupe rule: Source Listings -> Canonical Event (venue + start datetime + fuzzy title; uncertain -> review queue); venue-manager data wins conflicts; keep all ticket/source links.
- Delivery order: finish and host M1 before starting M2/M3, then add on top of the live deployment (ADR 0010).

## Proposed repo layout (implementation detail, confirm before coding)
```text
/apps/mobile          # Expo RN consumer app
/apps/web             # React venue-manager/admin portal
/services/api         # Python API (REST/JSON)
/services/worker      # Python ingestion/sync worker
/packages/shared      # shared types/contracts (OpenAPI-generated TS types, etc.)
/infra                # local dev + deploy manifests (docker compose, env templates)
/docs                 # spec/ADRs/glossary
```
(If preferred, API+worker can live in one Python package with separate entrypoints.)

## Milestone 1 — Consumer discovery foundation (first shippable)
**Goal:** a usable Campania music-event map app powered by admin-seeded/manual data.

### M1.1 Backend foundation
- Postgres + PostGIS schema/migrations for: users, roles, sessions/accounts, venues, events, source_listings, ticket_links, saved_events, followed_venues, outbound_click_aggregates, admin audit log (minimal).
- Canonical IDs + external source ID fields for idempotent imports (used later, designed now).
- Event lifecycle/status fields (`scheduled/cancelled/postponed/sold_out/ended`), publish/visibility flags, `starts_at/ends_at` (timestamptz), Europe/Rome handling.
- Venue geo fields (lat/lng, address components, normalized name/address).
- API auth: anonymous access for public read endpoints; Apple/Google/email+password; email verification + password reset; role-based access.
- MinIO integration for event images (upload/presign/store metadata).
- Seed/admin command to create admin user and seed Campania venues/events.

**Acceptance:** migrations run cleanly; admin can seed venues/events; public event/venue read endpoints return map-ready data.

### M1.2 Consumer mobile app (Expo RN)
- Mapbox map as main view + draggable list bottom sheet.
- Location permission flow: GPS center + 25km radius default; denied => Naples center + city/province picker.
- Search/filter/sort: text (title, venue, city/comune, genre/type, lineup text), date presets/range, radius, genre/type, free/paid, tonight; sort soonest (default) / nearest.
- “Search this area” on pan/zoom; radius + city/province controls.
- Event detail: status badge, venue, date/time, price, description/lineup, image, map/location, ticket/source links.
- Ticket link behavior: primary CTA “Biglietti / Info” + “Altre fonti”; outbound open + anonymous aggregate click count API call.
- Anonymous browse; register/login to save events and follow venues; saved/followed screens.

**Acceptance:** on a seeded Campania dataset, user can find an event by map/date/area/text, open detail, tap ticket link, and save/follow after login.

### M1.3 Minimal admin data entry (for M1 ops)
- Minimal admin-only way to create/edit/publish venues and events (can be simple protected endpoints + basic web admin screen or Django-style internal page; replaced/expanded in M3).
- Ensure venue address -> Mapbox geocode + manual pin adjust.

**Acceptance:** admin can publish a new event and see it in the mobile app without DB surgery.

## Milestone 2 — Ingestion pipeline
**Goal:** periodic, idempotent imports from initial sources into review/publish flow.

### M2.1 Worker/platform
- Job queue + scheduler (every 6h) + admin-triggered “run now”.
- Source adapter interface: fetch -> raw payload store -> normalize -> upsert Source Listing.
- Raw payload + external source ID stored for idempotency/debug/replay.
- Structured run logs/errors visible to admin.

### M2.2 Source adapters (v1 starters)
- TicketOne adapter (API/feed first; respectful scrape fallback only if needed).
- Eventbrite adapter (API preferred).
- Manual/admin entry adapter (same normalization path).

### M2.3 Normalization, dedupe, publish gate
- Normalize to Source Listing fields (title, start/end, venue name/address, geo, category, price, image ref, ticket/source URLs, source IDs).
- Auto-geocode venue/address (Mapbox) when missing geo; flag failures for review.
- Dedupe into Canonical Event using venue + start datetime + fuzzy title; confidence scoring.
- Auto-publish only when minimum fields present and confidence high; else queue for review.
- Merge rules: keep all source/ticket links; venue-manager-approved data wins conflicts.

**Acceptance:** scheduled run imports Campania events from TicketOne/Eventbrite/manual source, creates Source Listings, auto-merges/publishes valid records, and queues ambiguous/incomplete ones.

## Milestone 3 — Venue portal & moderation backoffice
**Goal:** venue self-serve publishing with admin control.

### M3.1 Venue manager portal
- Signup/login (Apple/Google/email+password) with role-aware access.
- Create venue profile or claim existing venue (claim-first UX when venue exists).
- Venue/event forms (quick-add + full form), image upload to MinIO, Mapbox address autocomplete/geocode + pin adjust.
- Event management: create/edit/cancel/postpone/sold-out; lifecycle/status visible.
- Dashboard: submission/claim status (pending/approved/rejected with reason).

### M3.2 Admin moderation/backoffice
- Queues: venue approvals/claims, event approvals, dedupe review, source sync status/manual run/errors.
- Actions: approve/reject (reason), edit-then-approve, merge venues, merge/link source listings, select primary ticket link, unpublish/suspend venue or event.
- Audit log for moderation/publish actions.

**Acceptance:** a new venue manager can sign up, claim/create venue, submit event; admin approves; event appears in mobile app; later manager edit publishes immediately for approved venue; dedupe conflicts are resolvable in queue.

## Cross-cutting work (all milestones)
- **Observability:** structured logs, job run metrics, error tracking (privacy-safe), health checks.
- **Security:** RBAC, input validation, rate limits on auth/public endpoints, signed/upload constraints for MinIO, secrets management.
- **Data quality:** timezone/DST tests (Europe/Rome), dedupe test fixtures, source adapter contract tests.
- **Privacy/GDPR:** Italian privacy/cookie copy as needed, account delete/export basics, aggregate-only click counts.
- **Testing (TDD where practical):** unit tests for dedupe/normalization/lifecycle; API integration tests (Postgres/PostGIS); E2E smoke for M1 mobile critical path.
- **Performance:** geo indexes (PostGIS), pagination/bounds queries for map, image sizing/CDN-ready URLs.

## Key risks / validation spikes (do early)
1. **TicketOne/Eventbrite access path for Campania**: confirm official API/feed/terms before building scraper.
2. **Mapbox geocoding quality for Italian addresses/comuni**: validate with real Campania venue samples; keep pin-adjust fallback.
3. **Dedupe quality**: tune venue+time+fuzzy-title thresholds with real imported data; keep review queue.
4. **Expo + Mapbox integration**: confirm RN/Expo Mapbox SDK/build config for iOS+Android early in M1.
5. **Auth across RN + React web + Python API**: pick token/session strategy compatible with Apple/Google/email+password and role checks.

## Definition of done (v1 baseline)
- M1 complete and hosted for Campania discovery on seeded data (deployed as-is before M2 starts — ADR 0010).
- M2 imports TicketOne+Eventbrite+manual into dedupe/review/publish pipeline on 6h schedule + manual run.
- M3 enables venue-manager self-serve + admin approval/moderation.
- All decisions in `docs/PRODUCT-SPEC.md` and ADRs remain true (or changes recorded as new ADRs).
