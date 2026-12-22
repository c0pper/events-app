# M1 remaining work

## Notes

- Issues are tracked on GitHub (`c0pper/events-app`, #2–#5). The local files in
  `.scratch/m1/issues/` mirror them with the agent brief plus the resolution
  answer.

## Near-term goal

Host the M1 consumer product as it stands, once complete, **before** starting
M2/M3 — verify the whole stack is deployable, then add on top of the live
deployment (ADR `0010-host-milestone-1-before-m2.md`). Hosting requirements and
M1 scope are in ADR 0009.

## Status

- 01 Mapbox setup in Expo — resolved (#2)
- 02 Auth + save/follow endpoints — resolved (#3)
- 03 Seed + admin data entry — resolved (#4). `events-seed` also creates a
  verified demo consumer (`demo@example.com` / `demo-password-123`); image
  storage is S3-compatible with LocalStack in dev (MinIO stopped publishing
  images).
- 04 Map discovery UI — resolved (#5)
- Follow-up device visual pass done on an Android 16 (API 36) emulator,
  fixes in `ff73dca` (safe-area insets in modals, location timeout + last-known
  fallback, filter panel height, "Cerca in quest'area" above the sheet,
  "1 evento" copy). Procedure and emulator gotchas live in the
  `android-visual-pass` skill.

## Remaining M1 gaps and complexity

M1 acceptance is met for a local demo. These are the gaps between that and a
hosted, production-ready M1 (ordered roughly by how soon they are needed).

- **Rate limiting (API auth + public endpoints)** — Small–Medium. Nothing
  exists yet. In-process limits are fine for a single instance; production
  (multi-worker) needs a shared store (DB/Redis). Do this before real email so
  reset-request spam has a ceiling.
- **Real email delivery** — Medium. API side is small: `EmailSender` protocol,
  verification/reset tokens and endpoints already exist and are tested; needs a
  real provider transport (Resend/SES/Postmark/SMTP), Italian templates,
  config, deliverability (SPF/DKIM domain). The bigger half is mobile UX:
  forgot-password screen, reset-from-link, verify-email deep link / resend —
  none exist yet. External: provider account + domain for the last mile.
- **Real Apple/Google token verification** — Medium–Large overall.
  - API: Small. Replace `UnverifiedProviderVerifier` with a JWKS verifier
    (Google + Apple key fetch/cache, signature/iss/aud/exp/nonce, client-ID
    config). Protocol, `provider/signin`, `provider/link`, conflict logic and
    tests already exist; tests can use locally generated keys.
  - Mobile: Medium–Large. Real Apple/Google sign-in native modules
    (`expo-apple-authentication`, Google Sign-In), config plugins /
    entitlements, Android OAuth client + signing fingerprints, and the
    "email already exists → sign in then link" flow. External: Apple Developer
    + Google Cloud credentials; end-to-end only verifiable on device.
- **Real-device smoke check** — Small effort, hard dependency. Android
  physical device: install the dev build, confirm a real GPS fix triggers the
  25 km auto-radius + fly-to (emulator GMS location returns no fix, so that
  branch was simulation-only). iOS has never been built/run — needs macOS/Xcode
  or EAS + Apple provisioning; likely small iOS-only layout fixes.
- **Account export/delete UI** — Small. API (`GET /me/export`, `DELETE /me`)
  and tests exist; add buttons/confirm flow in `ProfileModal`, clear
  SecureStore and sign out on delete.
- **Live Mapbox geocoding check** (plan risk #2) — Small. `MapboxGeocoder` has
  unit tests with mocked HTTP only and the API has no `MAPBOX_TOKEN`
  configured; try real Campania addresses to validate accuracy and the
  manual-pin fallback.
- **Hosting / deployment (ADR 0009 TBD)** — Large, decision-heavy. Choose a
  platform that runs API + worker, Postgres/PostGIS, S3-compatible storage,
  web portal and Expo builds; add deploy manifests, secrets, TLS/domains, prod
  settings (`ENVIRONMENT=production` already hardens settings and disables the
  provider stub). **This is the gate to the near-term goal.**
- **Admin data entry** — not an M1 gap. Protected endpoints + tests satisfy
  M1.3; the admin/venue portal is M3 by plan.
