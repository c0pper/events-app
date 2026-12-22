# M1 remaining work

## Notes

- Issues are tracked on GitHub (`c0pper/events-app`, #2–#5). The local files in
  `.scratch/m1/issues/` mirror them with the agent brief plus the resolution
  answer.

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

## M1 known gaps

- Real email delivery for signup verification (token sender is a local stub).
- Apple/Google provider verification is a local stub behind the documented
  `ProviderVerifier` boundary; replace before any deployment.
- Visual pass on a real physical device (emulator GMS location returns no fix,
  so the granted-location branch was verified with a simulated position).
