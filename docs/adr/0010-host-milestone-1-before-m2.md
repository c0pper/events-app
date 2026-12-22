# Host milestone 1 before building M2 and M3

The near-term goal is to deploy the M1 consumer product as it stands, as soon as M1 is complete, before starting ingestion (M2) or the venue/admin portal (M3). We prefer to verify the whole stack is deployable — API, Postgres/PostGIS, S3-compatible storage, mobile builds — and then add on top of a running deployment, rather than build every milestone first and only deploy at the end.

## Considered options

- **Build M1–M3, then host once** — rejected: deployability problems (runtime settings, storage, native builds, secrets) would surface only after the most work is sunk, and the live deployment would not be exercised until late.

## Consequences

- The hosting-platform choice left open in ADR 0009 is made as part of finishing M1, not after M2/M3.
- M1 gaps that only bite in a deployed system (rate limiting, real email delivery, real Apple/Google token verification, hosting/deploy setup) come before M2; their sizing is tracked in `.scratch/m1/map.md`.
- Every later milestone ships as an incremental change to an already-live deployment.
