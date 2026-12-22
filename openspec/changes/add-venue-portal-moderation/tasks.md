# Tasks

## 1. Ownership schema and services

- [ ] 1.1 Add migration for `venue_managers` and `venue_claims` (with statuses, reasons, partial unique pending-claim index, FKs) and SQLAlchemy models; verify `alembic upgrade head` and downgrade on the test database plus model unit tests.
- [ ] 1.2 Implement ownership service: create-venue submission, claim submission (self-serve `is_venue_manager` upgrade, duplicate pending prevention), approve (verify venue + link + audit), reject with reason; verify unit/integration tests cover each transition and audit rows.

## 2. Manager API

- [ ] 2.1 Add `/api/v1/me/venues` (list with claim statuses/reasons), `POST /me/venues` and `POST /me/venues/{id}/claim` endpoints; verify tests for new accounts becoming managers, pending states and duplicate claims.
- [ ] 2.2 Add `/api/v1/me/events` create/update scoped to managed Venues: immediate publish + audit for verified Venues, unpublished pending state otherwise, `field_authority` updates; verify tests for the permission matrix (non-manager, unlinked Venue, linked pending Venue, linked verified Venue, other manager's Venue).
- [ ] 2.3 Allow presigned event-image upload for Venue Managers (shared upload route) while keeping attachment ownership-scoped; verify tests for manager presign success, consumer 403 and upload roundtrip.
- [ ] 2.4 Document manager endpoints and role rules in `services/api/README.md`; verify names/paths match implementation.

## 3. Admin moderation API

- [ ] 3.1 Add moderation queue endpoints (claims, pending manager events), approve/reject-with-reason, edit-then-approve, suspend/restore Venue, unpublish Event, select primary Ticket Link; verify admin-only 401/403 checks and audit entry per action.
- [ ] 3.2 Implement Venue merge endpoint and service (re-point events, listings, managers, claims; exclude source Venue); verify tests cover a fixture graph, public queries excluding merged Venue, and audit entry.
- [ ] 3.3 Add tests for ingestion queue passthrough (runs/review endpoints exist from M2) and verify moderation actions like merging a Source Listing surface in the API used by the portal.
- [ ] 3.4 Add `record_audit` helper if not already present from M2 and apply it to existing admin write endpoints that lack it; verify audit rows for venue/event/ticket-link mutations.

## 4. Web portal scaffold

- [ ] 4.1 Scaffold `apps/web` (Vite + React + TypeScript + React Router + lint/test setup), API client, session context with sign-in/sign-up/refresh/provider sign-in, role guards; verify `npm run build`, `npm test`, typecheck and lint pass and the new CI `web` job is green.
- [ ] 4.2 Add shared validation helpers (Europe/Rome datetimes, price, required publish fields) with Vitest tests; verify helpers match API rules.

## 5. Venue Manager portal screens

- [ ] 5.1 Build login/sign-up and dashboard screens (venues, claims, events with statuses and rejection reasons); verify with component tests and manual browser smoke.
- [ ] 5.2 Build Venue submit/edit/claim screens with Mapbox address search, map preview and draggable pin override; verify manual browser check shows suggestion fill and pin override persisted.
- [ ] 5.3 Build Event quick-add/full forms, image upload/preview and lifecycle actions; verify component tests for validation and browser smoke for immediate publish on a verified Venue vs pending on an unverified one.

## 6. Admin backoffice screens

- [ ] 6.1 Build queues pages: venue claims/submissions, pending events, dedupe review, ingestion runs (status/errors/manual run) with detail views; verify component tests for list rendering and actions.
- [ ] 6.2 Build moderation actions UI: approve/reject with reason, edit-then-approve, venue merge, source-listing merge, primary Ticket Link selection, unpublish Event, suspend/restore Venue; verify each action calls the API and refreshes queues.
- [ ] 6.3 Verify an audit view or audit entries are visible/reported after actions (component test or documented API query); verify every UI action leaves an audit row.

## 7. Verification and wrap-up

- [ ] 7.1 Run the acceptance scenario end to end (API + portal + mobile host build if available): new manager signs up, claims/creates a Venue, submits an Event, admin approves, Event appears in the mobile app; a later manager edit on the approved Venue publishes immediately; a dedupe conflict is resolved in the queue. Record results.
- [ ] 7.2 Run `uv run ruff check .`, `uv run pytest -q` (services/api), `npm test`/`tsc`/lint/build in `apps/web`, and mobile checks; verify all pass and CI (api, mobile, web jobs) is green.
- [ ] 7.3 Update `apps/web/README.md`, root README (portal run instructions), `.scratch/m1/map.md`/implementation plan M3 status; verify docs commands run as written.
