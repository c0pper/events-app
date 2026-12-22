# Design

## Context

`services/api/src/events_api/routers/me.py` implements `GET /me/export` (returns `{user, saved_event_ids, followed_venue_ids}`) and `DELETE /me` (deletes the account row; saved/followed rows cascade; tokens become unusable because the user row is gone). Both are covered by `tests/test_me.py`. The mobile `ProfileModal` shows the signed-in lists and "Esci" when a session exists; `SessionContext` holds `session` and persists it in `expo-secure-store`; `EventMapScreen` keeps saved/followed id sets and already reloads them from the API on session change, so clearing the session clears the sets via the existing `useEffect`/derived `new Set(session ? savedIds : [])` behaviour (ids are only displayed for an active session). No mobile-side export/delete UI exists.

## Goals / Non-Goals

**Goals:**
- Reachable export and deletion flows inside the existing profile modal without new navigation or dependencies.
- Deletion always clears the secure-store session and all local account state.
- Errors never leave the app in a half-signed-out state.

**Non-Goals:**
- API changes (existing endpoints suffice), re-authentication/password prompt before deletion, data download as a `.zip`, or web portal controls.
- Re-downloading profile data; export is a raw JSON payload from the API.

## Decisions

- **Export presentation**: call `GET /me/export`, build a small pure-formatted JSON string (`JSON.stringify(export, null, 2)`) plus a one-line summary ("Profilo, N eventi salvati, M locali seguiti"); present via React Native's `Share.share({ title, message })` with the JSON as the message (no new dependency). Show loading while pending; on error show `ApiError` message and keep the action available.
- **Delete confirmation**: React Native `Alert.alert` with the destructive style (`Elimina account` / `Annulla`), message stating irreversibility and that saved/followed data is removed. Confirm triggers `DELETE /me` (204). On success: `setSession(null)` (which deletes the SecureStore entry), reset local saved/followed id lists in `EventMapScreen` through a new `onAccountDeleted` callback passed to `ProfileModal` (in addition to the existing `onSavedChanged`/`onFollowedChanged` reload callbacks), close the profile modal, and show the signed-out auth form. On failure: keep signed-in state and show the error inline.
- **401 handling**: if either call returns 401, reuse the existing pattern — clear session and reopen the auth form.
- **Map screen wiring**: `EventMapScreen` already derives `savedSet`/`followedSet` from `session`, and `useEffect` reloads them when `session` changes. Add an explicit `clearAccountState` callback (`setSavedIds([]); setFollowedIds([])`) invoked on delete success so stale ids cannot flash if a new session signs in quickly.
- **Helper tests**: extract `formatExportSummary(export)` (pure) in `src/lib/export.ts` and unit test pluralisation/labels; error mapping is covered by existing `ApiError` usage and the jest live-api project pattern if desired.

## Risks / Trade-offs

- [No re-authentication before destructive delete] → acceptable for M1 with an explicit destructive confirmation dialog; the bearer token already proves possession. Re-auth/password confirmation noted as a future hardening option.
- [Share sheet not available on all platforms] → `Share.share` is supported by React Native on Android/iOS; failure falls back to the inline error.
- [Large export payload in a share message] → M1 accounts have small lists (ids only); acceptable. Future export endpoint can serve a file URL.
