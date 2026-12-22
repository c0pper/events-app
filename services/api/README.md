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
