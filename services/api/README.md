# API (Python)

Backend API for mobile app and web portal.

## Responsibilities
- Public read endpoints for events/venues/map search
- Auth (Apple/Google/email+password), roles, sessions
- Saved events / followed venues
- Venue/event submission & moderation endpoints
- Outbound click aggregate recording (anonymous)
- MinIO-backed image metadata/upload flow

## Run locally
```bash
docker compose -f ../infra/docker-compose.yml up -d db   # Postgres + PostGIS
cp ../.env.example .env                                  # adjust as needed
uv sync
uv run alembic upgrade head
uv run uvicorn events_api.app:app --reload
```

## Testing
Integration tests run against the compose Postgres using a throwaway
`events_api_test` database that is rebuilt from the alembic migrations on every
session and truncated between tests:

```bash
docker compose -f ../infra/docker-compose.yml up -d db
uv run pytest
```

`uv run ruff check .` must pass as well.

## Seeding (M1)
`uv run events-seed` creates an admin account and a representative Campania
dataset (8 venues, 12 events across lifecycle states, 10 ticket links).
It is idempotent: re-running updates in place and never duplicates.
Pass `--admin-email` / `--admin-password` (or leave the defaults for local
development — the default password is logged with a warning).

## M1 admin write endpoints
Protected by the admin role (`/api/v1/admin/...`):
- `POST/PATCH /admin/venues` — create/update; manual `latitude`+`longitude`
  always wins, otherwise the address is geocoded (Mapbox) when no pin exists.
- `POST/PATCH /admin/events` — create/update, `published` flag + status
  lifecycle; naive datetimes are interpreted as Europe/Rome.
- `POST/DELETE /admin/events/{id}/ticket-links` — one primary link per event,
  enforced automatically.
- `POST /admin/uploads/event-image` — presigns a direct image upload:
  returns `{object_key, upload_url}`; PUT the bytes to `upload_url`, then
  store `object_key` as the event's `image_key`. Jpeg/png/webp only.

## Event image storage
Images live in S3-compatible object storage (`MINIO_*` settings). The API
creates the bucket on first use with a **public-download** policy — images
are public content — and public event payloads expose plain object URLs
(`image_url`). Note: MinIO removed their images from public registries, so
the local compose stack runs LocalStack (S3 API) instead; any S3-compatible
server works in deployment.

Geocoding requires `MAPBOX_TOKEN` in the environment; without a token venue
writes still succeed (coordinates stay null until a manual pin is provided).

## Auth & identity providers
- Email+password accounts verify by email and support password reset; both
  flows are token-based (JWT, HS256) with a `token_version` guard that
  invalidates existing tokens after a reset.
- Apple/Google sign-in goes through the `ProviderVerifier` boundary in
  `core/auth.py`. The built-in `UnverifiedProviderVerifier` is a local-only
  stand-in: it decodes ID-token claims **without checking signatures** and is
  automatically disabled when `ENVIRONMENT=production` (or when
  `ALLOW_UNVERIFIED_PROVIDER_TOKENS=false`). Replace it with a verifier that
  validates signature, issuer and audience before deploying real providers.
- Consumers browse anonymously; saving events and following venues require an
  authenticated account (`/api/v1/me` endpoints). Account export and deletion
  are available at `GET /me/export` and `DELETE /me`.
