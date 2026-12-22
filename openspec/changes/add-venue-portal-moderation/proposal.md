# Proposal

## Why

M3 per `docs/IMPLEMENTATION-PLAN.md` adds Venue Manager self-serve publishing and the admin moderation backoffice on top of the hosted M1/M2 (ADR 0004). Today venue and event creation exists only through admin-only API endpoints, there is no ownership/claims model, the admin API has no moderation queues beyond raw CRUD, and `apps/web` is an empty placeholder. Venue Managers currently cannot sign up, claim a Venue, submit Events or see the status of their submissions.

## What Changes

- **Ownership model and API**: Venue Manager ↔ Venue links (`venue_managers`), venue submissions/claims with pending/approved/rejected status and reasons (`venue_claims`); self-serve manager capability on an authenticated account; admin approval grants venue verification and publishing rights; multiple managers per Venue and multiple Venues per manager.
- **Venue Manager portal** (`apps/web`, React + TypeScript): sign-in/sign-up with the same accounts and providers as mobile; dashboard of venues, claims and Events with statuses and rejection reasons; create-Venue or claim-Venue flows with Mapbox address search/geocode and manual pin adjust; quick-add and full Event forms (Europe/Rome times, price, lineup, Ticket Links); event image upload via presigned storage; lifecycle actions edit/cancel/postpone/sold-out/ended. For an approved Venue, manager Event changes publish immediately and are audited; unapproved flows remain pending admin approval.
- **Admin backoffice** (same web app, admin-only routes): queues for venue approvals and claims, pending event approvals, dedupe review (from M2), source sync status/manual run/errors (from M2); actions approve/reject with reason, edit-then-approve, merge Venues, merge/link Source Listings, select the primary Ticket Link, unpublish an Event, suspend/restore a Venue; every moderation action is audited.
- **API additions**: manager-scoped endpoints under `/api/v1/me` and ownership/permission checks; admin moderation endpoints for claims, events, venue merge, primary Ticket Link and suspend/unpublish; image presign allowed for Venue Managers; shared audit helper; schema migration.
- **Tests/CI/docs**: API tests for the ownership and moderation permission matrix and audit entries; web app with typecheck/lint/unit tests and a CI job; READMEs and implementation-plan/scratch updates.

## Capabilities

### New Capabilities
- `venue-ownership-and-claims`: Venue Manager submissions and claims, pending/approved/rejected lifecycle with reasons, admin approval linking managers to Venues and granting publishing rights, many-to-many ownership.
- `venue-manager-portal`: web portal sign-in and role-aware screens, Venue forms with address geocoding and pin adjust, Event forms and lifecycle actions with immediate publish for approved Venues, presigned image upload, status dashboard.
- `admin-moderation-backoffice`: admin queues and moderation actions (venue/claims, event approvals, dedupe review, ingestion ops, venue merge, source-listing link, primary Ticket Link selection, unpublish/suspend) with audit logging.

### Modified Capabilities
None.

## Impact

- `services/api`: new models/migration (`venue_managers`, `venue_claims`), routers for manager and moderation endpoints, permission helpers, presign access change, audit helper, tests
- `apps/web`: new React/TypeScript portal application, tests, CI job
- `packages/shared` (optional shared API types), `.env.example`, READMEs, `.github/workflows/ci.yml`
- Depends on: hosted M1 + M2 ingestion endpoints (`host-milestone-1`, `add-ingestion-pipeline`) and real provider sign-in (`verify-provider-tokens`).
