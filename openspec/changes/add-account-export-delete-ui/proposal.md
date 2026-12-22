# Proposal

## Why

The API already exposes GDPR basics for a registered Consumer — `GET /api/v1/me/export` and `DELETE /api/v1/me`, both tested — but the mobile app offers no way to reach them. Before hosting M1 (ADR 0010) a Consumer must be able to export their account data and delete their account from the app.

## What Changes

- **Mobile API client**: add typed `exportAccount(session)` and `deleteAccount(session)` calls with Italian error mapping.
- **Account area UI** (signed-in profile modal):
  - "Esporta i miei dati": fetches the export, presents a readable summary and offers the JSON through the system share sheet.
  - "Elimina account": destructive action behind an explicit confirmation dialog; on success clears the secured session, clears saved/followed state in the map screen, and returns to the signed-out state.
- **States and errors**: loading states for both actions, cancellation of either produces no change, failures keep the session intact and show the API error in Italian.
- **Docs/tests**: mobile unit tests for the export summary helper and error mapping; emulator visual verification via `android-visual-pass`; README and `.scratch/m1/map.md` updates.

## Capabilities

### New Capabilities
- `account-data-controls`: Consumer-facing account export and account deletion from the mobile account area, including confirmation, session cleanup and error behaviour.

### Modified Capabilities
None.

## Impact

- `apps/mobile/src/api/auth.ts` (two new calls), a small export formatting helper and tests, `apps/mobile/src/discovery/ProfileModal.tsx`, `apps/mobile/src/discovery/EventMapScreen.tsx` (clear in-memory saved/followed sets on delete)
- `apps/mobile/README.md`, `.scratch/m1/map.md`
- No API or schema changes expected (existing endpoints and tests are reused).
