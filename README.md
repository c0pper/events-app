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

## v1 milestones (summary)

1. **M1**: Consumer RN app (Mapbox map + list), seeded/manual data, search/filter/sort by date+area, event detail + outbound ticket links, anonymous browse + register/login to save/follow.
2. **M2**: Ingestion pipeline (TicketOne + Eventbrite + manual) with 6h sync + manual run, dedupe/review queue.
3. **M3**: Venue manager portal + admin moderation (claims/approvals/dedupe/source ops).
