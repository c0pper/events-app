# Events App (Campania)

Mobile-first product for discovering local music events in Campania, Italy.

## Structure

- `apps/mobile` — React Native (Expo) consumer app (map-first discovery)
- `apps/web` — React web portal (venue managers + admin)
- `services/api` — Python API
- `services/worker` — Python ingestion/sync worker
- `packages/shared` — shared contracts/types
- `infra` — local/dev deployment manifests
- `docs/` — product spec, ADRs, glossary, implementation plan

## Planning docs

- `docs/PRODUCT-SPEC.md` — v1 baseline (shared understanding)
- `docs/IMPLEMENTATION-PLAN.md` — milestone plan (M1–M3)
- `docs/adr/` — architecture/decision records
- `GLOSSARY.md` — domain language
- `openspec/changes/` — planned implementation changes (OpenSpec: run `openspec list` for status; each change has proposal, specs, design, tasks)

## v1 milestones (summary)

1. **M1**: Consumer RN app (Mapbox map + list), seeded/manual data, search/filter/sort by date+area, event detail + outbound ticket links, anonymous browse + register/login to save/follow.
2. **M2**: Ingestion pipeline (TicketOne + Eventbrite + manual) with 6h sync + manual run, dedupe/review queue.
3. **M3**: Venue manager portal + admin moderation (claims/approvals/dedupe/source ops).

Delivery order: M1 is finished and hosted before M2/M3 start, so later milestones are added on top of a live deployment (ADR `docs/adr/0010-host-milestone-1-before-m2.md`).

## Local development

Prerequisites: Docker, [uv](https://docs.astral.sh/uv/) (Python 3.12), Node.js + npm; JDK 21 and the Android SDK for the mobile app.

```bash
make infra-up      # Postgres+PostGIS and S3-compatible storage (LocalStack) in Docker
make api-migrate   # alembic upgrade head
make api-seed      # admin + demo consumer + Campania demo data (idempotent, safe to re-run)
make api-dev       # API on http://localhost:8000
```

Seeded local accounts: `admin@example.com` / `admin-password-123` (admin endpoints)
and `demo@example.com` / `demo-password-123` (verified consumer for save/follow).

Mobile app (development build — Expo Go is not supported because of the native Mapbox SDK):

```bash
cd apps/mobile
cp .env.example .env.local    # set EXPO_PUBLIC_MAPBOX_TOKEN to a public pk.… token
npm install
npx expo prebuild --clean
npx expo run:android          # or run:ios / an EAS development build
```

The app calls `http://localhost:8000` by default. On the Android emulator either
run `adb reverse tcp:8000 tcp:8000` or set `EXPO_PUBLIC_API_URL=http://10.0.2.2:8000`
in `.env.local`.

Checks:

```bash
make api-test      # pytest (needs the Postgres container: uses a throwaway events_api_test DB)
make mobile-check  # tsc --noEmit + expo lint + jest
```

CI (`.github/workflows/ci.yml`) runs the same checks on every push/PR, with PostGIS and LocalStack S3 service containers so the upload tests run for real, plus an Android prebuild and JS bundle export for the mobile app.

Package details:
- `services/api/README.md` — endpoints, auth/provider boundary, seeding, admin writes, image uploads
- `apps/mobile/README.md` — app behaviour, live API wiring test, emulator notes
- `infra/README.md` — local stack (LocalStack's S3 replaces MinIO, which no longer publishes images)
