# Design

## Context

`apps/web` is a README placeholder; the React portal does not exist. The API has admin endpoints (`routers/admin.py`: venues, events, ticket links, image presign) guarded by `get_current_admin`, user role flags (`is_consumer`, `is_venue_manager`, `is_admin`), a `venues.verification` enum (`unverified`, `pending`, `verified`, `suspended`), Events with `published`/`status`/`created_by_id`/`approved_by_id`, `audit_logs` table and admin `record_audit`-less direct writes; ingestion review endpoints arrive with M2 (`add-ingestion-pipeline`). Auth is bearer JWT (access + refresh) with provider sign-in endpoints (`verify-provider-tokens`). Mobile reuses the same API.

## Goals / Non-Goals

**Goals:**
- Self-serve manager onboarding: submit/claim Venue, admin approval, manage Events with immediate publish once approved.
- Admin backoffice queues and moderation actions over existing + new API endpoints, all audited.
- A separate React SPA with role-aware navigation and tests, deployable alongside the API later.

**Non-Goals:**
- Payments/affiliate features, messaging/notifications between admins and managers (statuses only), multi-language portal (Italian only), venue analytics, mobile portal.
- Replacing mobile flows or the M2 worker logic.

## Decisions

- **Web stack**: Vite + React + TypeScript SPA with React Router and a small typed API client (`apps/web/src/api`), mirroring the mobile client style (`ApiError`, bearer tokens). Rationale: API is already Python; a static SPA fits any static hosting and keeps the repo to two frontends. Next.js/SSR rejected (no SEO requirement; extra server runtime). Portal Italian copy only.
- **Web auth**: call existing `/auth/signin`, `/auth/signup`, `/auth/verify-email`, `/auth/refresh`, `/auth/provider/signin`; Google via Google Identity Services and Apple via Sign in with Apple JS both yield an ID token posted to the existing provider endpoint. Tokens kept in `localStorage` with automatic refresh and logout on 401 (SPA trade-off documented; HttpOnly cookies would need API session changes out of scope).
- **Schema migration 0005**: `venue_managers` (venue_id FK, user_id FK, created_by_id FK, created_at, PK(venue_id, user_id)); `venue_claims` (id, venue_id FK, manager_user_id FK, kind `create|claim`, status `pending|approved|rejected`, reason, created_at, resolved_at, resolved_by_id FK, partial unique index on (venue_id, manager_user_id) where status='pending'). A new Venue submission creates the Venue (`verification='pending'`) plus a `create` claim; a claim creates a `claim` row against an existing Venue. Approval sets `verification='verified'` (and `approved_by_id`), inserts `venue_managers`, marks the claim approved; rejection stores `reason`; self-serve manager capability: first submission/claim sets `users.is_venue_manager=True`.
- **Ownership and permissions**: helper `get_current_venue_manager` (authenticated + `is_venue_manager`); manager endpoints verify the Venue is linked via `venue_managers` for mutations; admin endpoints keep `get_current_admin`. Manager Event create/update: if all target Venues are verified and linked → `published=True` immediately with audit entry (per ADR 0004); otherwise saved with `published=False` pending admin approval (an `event` approval queue entry is simply the unpublished manager-owned event). Existing `/admin/events` PATCH continues for admins; extend admin/manager Event writes to set `events.field_authority` for touched fields (feeds M2 precedence).
- **Image upload**: move/duplicate the presign call to a route available to both admin and Venue Manager (`/api/v1/uploads/event-image` or role check on the existing router path), keeping object-key attachment scoped through the Event update ownership check. Existing `ensure_public_bucket`/`presign_event_image_upload` reused.
- **API surface**:
  - Manager: `POST /api/v1/me/venues` (new venue + create claim), `POST /api/v1/me/venues/{venue_id}/claim`, `GET /api/v1/me/venues` (my venues/claims with statuses/reasons), `GET/POST/PATCH /api/v1/me/events` (owned venues only), `GET /api/v1/me/dashboard` optional aggregate.
  - Admin moderation: `GET /api/v1/admin/moderation/claims`, `POST /admin/moderation/claims/{id}/approve|reject`, `GET /admin/moderation/events` (unpublished manager events), event approve/reject/edit-then-approve via existing PATCH + approve, `POST /admin/venues/{id}/merge` {target_venue_id}, `POST /admin/venues/{id}/suspend|restore`, `POST /admin/events/{id}/unpublish`, `POST /admin/events/{id}/ticket-links/{link_id}/primary`; ingestion queues reuse M2 endpoints (`/admin/ingestion/runs`, `/review`).
  - Venue merge re-points Events, Ticket Links (via events), Source Listings, `venue_managers`, `venue_claims` to target, clears/soft-deletes source Venue (`active=False`, verification `suspended` or merged marker in audit details) so public queries exclude it.
- **Portal structure**: routes `/login`, `/dashboard`, `/venues/new`, `/venues/:id/edit`, `/venues/:id/claim`, `/events/new`, `/events/:id/edit`, and `/admin/*` (queues). Components: layout with role-aware nav, `MapboxMap` wrapper for venue pin (Mapbox GL JS with `EXPO_PUBLIC_MAPBOX_TOKEN`-equivalent `VITE_MAPBOX_TOKEN` public token; address search via Mapbox Search/Geocoding REST from the browser), forms with shared validation helpers (`src/lib/validate.ts`), API hooks. State: lightweight React context for session; no Redux.
- **Tests/CI**: API pytest additions for ownership, permission matrix, moderation actions, merge integrity, audit rows; web Vitest + React Testing Library for API client/session/role guards and form validation helpers, `tsc --noEmit`, eslint; new CI `web` job (`npm ci`, typecheck, lint, test, `vite build`). Visual/manual smoke via the browser/emulator tooling and later hosted portal.
- **Hosting**: SPA built to static assets; deployment added to `docs/DEPLOYMENT.md` in a follow-up change or within hosting setup when the portal is ready (not in this change's required deploy).

## Risks / Trade-offs

- [Token storage in localStorage is XSS-exposed] → short-lived access tokens + refresh rotation, strict CSP on the SPA; documented trade-off; HttpOnly cookie sessions can replace later without API contract change for portal users.
- [Venue merge can orphan references or duplicate normalized names] → transactional merge in one service function with tests over a fixture graph (events, listings, managers, claims), audit record, and source Venue excluded from public queries.
- [Race between duplicate claims or approvals] → partial unique index on pending claims and row locking on claim resolution.
- [Mapbox browser token exposure] → public token restricted to portal domain in Mapbox dashboard; server-side geocoding remains fallback.
- [Scope size] → split apply into schema/API first (tasks 1–3), portal manager flows (4–5), admin UI (6), verification (7); each group has its own tests.
