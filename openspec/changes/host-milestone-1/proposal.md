# Proposal

## Why

ADR 0010 sets the near-term goal: host M1 as it stands once complete, before building M2/M3, to prove the whole stack is deployable and then add on top of a live deployment. Today only a local compose stack exists; the hosting platform is still TBD (ADR 0009), the API has no container image or deploy pipeline, and the mobile app has only development builds.

## What Changes

- **Hosting decision**: choose a managed platform meeting ADR 0009/0002 constraints (Python API, Postgres/PostGIS, S3-compatible object storage, HTTPS, secrets, room for the worker and web portal later) and record the choice in a new ADR.
- **API production packaging and config**: add a container image for the API, extend production settings hardening to fail fast on missing required configuration, and add a `--no-demo-user` seed mode so production bootstrap creates only the admin (never the known demo password).
- **Hosted environment**: provision Postgres/PostGIS and S3-compatible storage; deploy the API with automatic migrations before serving, admin bootstrap seeding, HTTPS health check, and persistent data verified across redeploys.
- **Release pipeline and rollback**: make deployment repeatable from the repository plus secrets (pipeline or documented release script), document and exercise a rollback path; add a hosted smoke-test checklist/script.
- **Mobile release build and device smoke**: produce release (non-dev-menu) builds configured with the hosted API URL and Mapbox token; verify the M1 Consumer flows on an Android device (including real GPS and permission-denial fallback) and on iOS.

## Capabilities

### New Capabilities
- `production-deployment`: hosted M1 production contract — hardened settings, persistent managed data services, automatic migrations and admin bootstrap, repeatable deploys with rollback, and a release mobile build verified on devices.

### Modified Capabilities
None.

## Impact

- New `services/api/Dockerfile` and `.dockerignore`, `services/api/src/events_api/core/config.py`, `services/api/src/events_api/seed.py`, deploy manifests/scripts, `.github/workflows/ci.yml` (optional deploy job), `docs/DEPLOYMENT.md` (new), new hosting ADR, `services/api/README.md`, `apps/mobile/app.json`/EAS config/env docs, `.scratch/m1/map.md`
- External prerequisites: hosting account(s), domain(s)/DNS for HTTPS and email deliverability, Mapbox token(s), SMTP credentials, Apple/Google provider credentials (from `verify-provider-tokens`), Apple Developer account for iOS.
