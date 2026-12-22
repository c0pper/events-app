# Tasks

## 1. Decisions and prerequisites

- [ ] 1.1 Evaluate candidate hosting platforms against the design criteria (PostGIS, S3-compatible public objects, container host, HTTPS, secrets, worker/portal headroom) and record the choice with rationale and resources in a new ADR; verify the ADR names the chosen Postgres/PostGIS, object storage, API host and mobile build path.
- [ ] 1.2 Confirm and record external prerequisites: API domain + DNS, email sending domain with SPF/DKIM/DMARC, Mapbox public token (and server geocoding token), SMTP credentials, Apple/Google provider credentials, Apple Developer account; verify each is listed with status in `docs/DEPLOYMENT.md`.
- [ ] 1.3 Confirm prerequisite M1 changes are done or explicitly deferred (rate limiting, email delivery, provider verification, export/delete UI, geocode validation); verify `.scratch/m1/map.md` and the OpenSpec change statuses match the decision.

## 2. API production packaging and hardening

- [ ] 2.1 Add `--no-demo-user` / `demo_email=None` support to `events-seed` and ensure production bootstrap skips the demo Consumer; verify `uv run pytest tests/test_seed.py -q` with a new test that production-mode seed creates the admin and no demo account.
- [ ] 2.2 Extend production settings validation to require Mapbox token, email transport, provider client IDs, storage credentials (`minio_secure=true`, non-default keys) and CORS origins; verify settings tests fail with named errors for each missing value and pass with a complete production env.
- [ ] 2.3 Add `services/api/Dockerfile` and `.dockerignore` building the API image with uv-managed dependencies; verify `docker build` succeeds and the container answers `/health` and runs `alembic upgrade head` against the local compose Postgres.
- [ ] 2.4 Document the production environment/secrets matrix in `services/api/README.md` or `docs/DEPLOYMENT.md`; verify every setting referenced by `config.py` is listed with required/optional and example.

## 3. Provision and deploy the hosted M1 API

- [ ] 3.1 Provision managed Postgres/PostGIS (verify `CREATE EXTENSION postgis` works), S3-compatible storage bucket, and the API service with env/secrets and HTTPS; verify a probe connection and migration run succeeds on the managed database.
- [ ] 3.2 Deploy the API with a release step that runs `alembic upgrade head` then the admin-only seed (`--no-demo-user`, admin credentials from secrets); verify HTTPS `/health` returns 200, `GET /api/v1/events` returns admin-created Events, and no demo Consumer account exists.
- [ ] 3.3 Verify persistence and media: create a Venue (with coordinates) and Event via the admin API, upload an event image via the presigned endpoint and attach it, redeploy the API, and verify the Event, coordinates and HTTPS public `image_url` still work; verify re-running the seed is idempotent.

## 4. Release pipeline, rollback and smoke script

- [ ] 4.1 Add a repeatable deploy path (CI deploy job gated on main or documented `scripts/deploy.sh`/Make target) that builds/pushes the image, runs migrations, releases and checks health; verify a deploy from repository + secrets only with no manual console edits.
- [ ] 4.2 Document rollback (redeploy previous image, snapshot/restore note) and test it once; verify the previous API version serves and existing data is preserved.
- [ ] 4.3 Add a hosted smoke script (`scripts/smoke_hosted.sh` or similar) covering health, public events list/detail, admin create venue/event, and anonymous click increment check; verify it passes against the hosted URL.

## 5. Mobile release build and device smoke

- [ ] 5.1 Configure mobile release build profile(s) with hosted `EXPO_PUBLIC_API_URL` and Mapbox token (EAS or local release), produce an Android release APK/AAB, install on a physical device, and run the smoke checklist: map + pins, GPS allowed (25 km) and denied (Naples fallback), filters/search, event detail, Ticket Link CTA opens and hosted click aggregate increments, signup/verify/sign-in, save/follow, export/delete; record each result.
- [ ] 5.2 Produce and verify the iOS release build (requires Apple Developer account/provisioning; if unavailable, document the blocker and exact next step); verify core discovery, sign-in and ticket-link flows on device/simulator and record results.
- [ ] 5.3 Write the hosted deployment guide (`docs/DEPLOYMENT.md`): URLs, architecture, deploy/rollback steps, secrets list, smoke checklists and observed results/screenshots (or links); verify everyREADME link resolves and the document matches the deployed setup.

## 6. Wrap-up

- [ ] 6.1 Update root `README.md`, `services/api/README.md`, `apps/mobile/README.md` with the hosted URL, release-build instructions and deploy pointer; verify commands run as written.
- [ ] 6.2 Update `.scratch/m1/map.md` hosting item to done (or record remaining device blockers) with commit reference; verify CI is green with the repository checks and any new deploy workflow.
