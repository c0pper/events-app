# Tasks

## 1. Mobile API client and pure helpers

- [ ] 1.1 Add `exportAccount(session)` and `deleteAccount(session)` to `src/api/auth.ts` using `withAuth`; verify the `live-api` jest project (with API running) returns the profile/saved/followed fields and a 204 delete, and error mapping via existing `ApiError`.
- [ ] 1.2 Add a pure `formatExportSummary(export)` helper with Italian labels/pluralisation and unit tests; verify `npm test` covers 0/1/many saved events and followed venues.

## 2. Account area UI

- [ ] 2.1 In `ProfileModal` signed-in view add "Esporta i miei dati" with loading state, summary + JSON displayed and system `Share.share` action; verify via jest/unit where feasible and emulator screenshot showing summary/share sheet.
- [ ] 2.2 Add "Elimina account" with destructive confirmation `Alert`; verify cancel sends no request and confirm calls `DELETE /me`, clears session (SecureStore) and shows the signed-out form.
- [ ] 2.3 Wire `EventMapScreen` to clear saved/followed id state on deletion and show the signed-out state; verify emulator flow: sign in, save an event and follow a venue, delete account, confirm the account modal is signed out and a subsequent `GET /me/saved-events` with the old token fails 401.
- [ ] 2.4 Verify failed export and failed delete (simulate network error / API 500) keep the Consumer signed in with an Italian error and no lost local state; verify via jest or emulator check.

## 3. Verification and docs

- [ ] 3.1 Confirm the endpoints are unchanged and existing API tests (`tests/test_me.py`) still pass: `cd services/api && uv run pytest tests/test_me.py -q`.
- [ ] 3.2 Run the `android-visual-pass` emulator flows for export and delete with the demo Consumer account; verify screenshots show both controls, confirmation dialog, signed-out state after deletion, and re-registration with the deleted email works.
- [ ] 3.3 Update `apps/mobile/README.md` (account data controls section) and `.scratch/m1/map.md` (item done with commit reference); verify final checks: `npx tsc --noEmit`, `npx expo lint`, `npm test`, `uv run ruff check .`, `uv run pytest -q` all pass.
