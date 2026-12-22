# Design

## Context

ADR 0010 says to host M1 before M2/M3; ADR 0009 lists hosting requirements and leaves the platform TBD. Locally, `infra/docker-compose.yml` runs `postgis/postgis:16-3.4` and `localstack/localstack:3.8` (S3 on 9000); the API is a uv-managed Python 3.12 FastAPI app (`services/api`) using settings in `core/config.py` (`harden_production` currently only rejects the default `SECRET_KEY` and forces the provider stub off), `events-seed` (currently always creates the demo Consumer `demo@example.com` with a default password), and Alembic migrations. The storage helper creates the media bucket with a public-download policy and `media_url` returns `http(s)://<minio_endpoint>/<bucket>/<key>` using `minio_secure`. CI runs tests but has no deploy step. Mobile builds are dev-client builds; EAS is not configured.

## Goals / Non-Goals

**Goals:**
- A live hosted M1 (API + managed Postgres/PostGIS + S3-compatible storage) reached over HTTPS, deployed repeatably, with migrations and admin bootstrap.
- Release mobile builds pointing at the hosted API, smoke-verified on Android physical and iOS.
- A rerunnable smoke check against the hosted API.

**Non-Goals:**
- M2 worker/ingestion, web portal hosting, autoscaling/HA, zero-downtime deploys, APM/alerting beyond platform logs and health check, CDN (S3 provider/CDN optional).
- App-store publication (internal/test distribution of release builds is enough to verify).

## Decisions

- **Platform criteria** (selection recorded in a new ADR, task 1.1): managed Postgres with PostGIS extension support; S3-compatible object storage with per-bucket public-read policy and plain HTTPS object URLs; a container (or buildpack) runtime for the Python API with env-based secrets; HTTPS/health checks; an option to add the M2 worker and M3 React portal; managed TLS and scheduled jobs later. Recommended shape: one PaaS that offers managed Postgres + S3-compatible storage + container hosting (so no cloud-account sprawl) with EAS for mobile builds; exact provider chosen in apply and recorded in the ADR (affects cost/accounts, not the specs).
- **API container**: multi-stage `services/api/Dockerfile` (python:3.12-slim base, install uv, `uv sync --frozen --no-project`? — use `uv sync --frozen --no-dev`, copy `src`/`alembic`/`alembic.ini`, run via `uv run uvicorn events_api.app:app --host 0.0.0.0 --port ${PORT:-8000}`). `.dockerignore` excludes `.venv`, tests, caches. No SQLite/Postgres client needed at runtime (asyncpg/psycopg wheels).
- **Migrations on release**: run `uv run alembic upgrade head` as a release/pre-deploy command before the new version serves traffic (not in app startup, avoiding races and crash loops). A deploy job runs: backup/snapshot note → build/push image → run migrations → release new image → health check. Rollback = redeploy previous image; migrations are kept backward compatible for one release where practical (expand/contract), and a DB snapshot is taken before migrating.
- **Admin bootstrap without demo account**: add `--no-demo-user` to `events-seed` (`run(..., demo_email=None)` skips the demo account); production release runs `events-seed --admin-email <admin> --admin-password <secret> --no-demo-user`. Seed remains idempotent (existing upserts). Document that `--admin-password` is required in production and comes from a deploy secret.
- **Config hardening**: extend `Settings.harden_production` (and/or field validators) to require: explicit `secret_key` (already), `allow_unverified_provider_tokens` false (already), `mapbox_token`, `smtp_host` + `email_from` (from email change), provider client IDs (from verification change), object-storage credentials not left at local defaults (`minio_access_key`/`minio_secret_key`, `minio_secure=true`), and `cors_origins` configured. Local compose defaults must fail validation when `ENVIRONMENT=production`. Production validation errors must name the missing variable.
- **Storage URL**: reuse `MINIO_*` settings as generic S3 settings; set `MINIO_ENDPOINT` to the provider endpoint without scheme, `MINIO_SECURE=true` so `media_url` yields HTTPS; verify path-style works with the chosen provider (LocalStack/boto/minio clients default path-style; AWS S3 accepts path-style for existing buckets; if virtual-host style is needed, note endpoint format).
- **Secrets**: all through platform env/secret stores; `.env.example` updated with every new variable; no real secrets in repo or CI logs.
- **Deploy automation**: extend `.github/workflows/ci.yml` with a deploy job gated to `main` (needs provider CLI token in Actions secrets) or a `scripts/deploy.sh`/`make deploy` if the platform's CLI is simpler; either way the procedure is documented in `docs/DEPLOYMENT.md` with exact commands and required secrets. CI test jobs stay required before deploy.
- **Mobile release builds**: add `eas.json` profiles (e.g. `preview` internal Android APK + iOS ad-hoc/simulator, `production` app-store later) and document `EXPO_PUBLIC_API_URL=https://<hosted-api>`, `EXPO_PUBLIC_MAPBOX_TOKEN` as build-profile env; the release build excludes the dev-menu overlay. iOS needs an Apple Developer account/provisioning profile (flagged as prerequisite; if unavailable, record blocker). Android smoke build installed via `adb install`.
- **Hosted smoke checks**: `docs/DEPLOYMENT.md` contains a checklist plus a small shell/HTTP script (e.g. `scripts/smoke_hosted.sh`) exercising health, events list, signup→verify (token from log/email or test helper?), sign-in, save/follow, click count and admin create venue/event; for the email-verification step in smoke use the real inbox or a documented test admin flow — keep the script to API-level checks that do not require inbox access (register/signin with a pre-seeded? no demo in prod…). Decision: script covers health, events list/detail, anonymous click increments (verify via admin/DB query?), admin create venue/event with admin token. Full Consumer flows incl. inbox are checked on device checklist against the hosted API with the real email provider.
- **Health endpoint**: keep `/health` as liveness (200) — it is the platform health check; no DB dependency added for M1 to avoid restart loops when DB is briefly unavailable.

## Risks / Trade-offs

- [Provider lacks PostGIS or disallows `CREATE EXTENSION`] → verified while evaluating platform (task 1.1 runs a probe migration on the managed DB) before committing to it.
- [Public-read S3 bucket policy differs per provider] → `ensure_public_bucket` uses standard PutBucketPolicy; verify anonymous GET on one object; if provider needs IAM/CDN instead, adapt bucket setup in deploy docs.
- [Email deliverability / links use production deep-link scheme] → DNS SPF/DKIM/DMARC configured during prerequisites; email change already builds `eventsmobile://` links.
- [Migrations break rollback] → snapshot before deploy; forward-only migrations; rollback is previous image + compatible schema.
- [iOS build blocked on Apple account] → task records blocking state; Android + API hosting still satisfy the deployability goal.
- [Mapbox public token abuse] → restrict token by platform/bundle where feasible; usage limits in Mapbox dashboard.

## Open Questions

- Final hosting platform and production domains (API hostname, email sending domain) — resolved in the first apply tasks and recorded in the new ADR; no effect on the deployment contract above.
