# Events mobile app (Expo)

Consumer-facing React Native app for Campania music-event discovery:
a map-dominant screen with a draggable event list sheet, text/date/area
filters, soonest/nearest sorting, and an event detail screen with ticket
CTAs (anonymous browsing, no login required).

## Setup

1. Start the local stack and API from the repo root (root `README.md`,
   "Local development").
2. Copy `.env.example` to `.env.local` and fill in:
   - `EXPO_PUBLIC_MAPBOX_TOKEN` — a **public** Mapbox token (`pk.…`),
     restricted in the Mapbox dashboard where possible. No secret Mapbox
     download token is needed to build (`@rnmapbox/maps` 10.3 / Mapbox 11.33
     resolves from Mapbox's Maven repo anonymously).
   - `EXPO_PUBLIC_API_URL` — the events API base URL (no trailing slash).
3. On the Android emulator reach the API with `EXPO_PUBLIC_API_URL=http://10.0.2.2:8000`,
   or run `adb reverse tcp:8000 tcp:8000` and keep `localhost`.

## Running the app

Because `@rnmapbox/maps` includes native code, Expo Go is not supported.
Use a development build:

```bash
npm install
npx expo prebuild --clean
npx expo run:android   # or: npx expo run:ios
npm start
```

## How it behaves
- **Location**: with permission the map centers on the device and searches a
  25 km radius; when denied it falls back to Naples with region-wide results.
- **Search & filters**: free text (title, venue, city, category, lineup),
  date presets (Oggi, Stasera, Weekend, 7/30 giorni), radius, province,
  city, category and free-only. Naive times are always Europe/Rome.
- **Area**: after panning, "Cerca in quest'area" re-runs the search around
  the new map center; radius changes re-center the camera.
- **Sort**: soonest (default) or nearest, using the device location or the
  current map center.
- **Ticket links**: the primary CTA ("Biglietti / Info") records an anonymous
  aggregate click via the API and then opens the external URL.
- **Account (optional)**: browsing is anonymous. The top-bar account button
  opens the personal area: sign in / register (email+password) and, once
  logged in, the Salvate/Seguiti lists. The event detail screen offers
  "Salva evento" and "Segui il locale"; tapping them while signed out
  opens the sign-in form. Sessions live in `expo-secure-store`.
  - Email signup needs the verification email; for local demos use the
    seeded consumer account (`demo@example.com` / `demo-password-123` from
    `uv run events-seed`).

## Live wiring test
`npm test` runs two jest projects: the unit suite and `live-api`, which
exercises the app's real client against a running backend. It no-ops with
a warning when the API is unreachable. To run it for real:

```bash
# in services/api:
uv run events-seed
uv run uvicorn events_api.app:app --port 8000
# then, with EXPO_PUBLIC_API_URL pointing at it:
EXPO_PUBLIC_API_URL=http://localhost:8000 npm test
```

## Commands
```bash
npm start
npm run android
npm run ios
npm test          # jest: unit + live-api projects
npx tsc --noEmit
npx expo lint
npx expo-doctor
```

## Emulator notes (verified on Android 16 / API 36 x86_64)
- Use hardware GL when launching the AVD (`emulator -avd <name> -gpu host`):
  with SwiftShader, Mapbox Standard style shaders exceed the software GL
  uniform limit and the map renders black.
- Headless emulators need `-no-passive-gps` for `adb emu geo fix` to inject
  positions. Even then, Google Play services' fused location provider in the
  `google_apis` image returned no fix in our test environment, so the app
  exercised its fallback path (Naples center, "Tutta la regione", province/city
  filters); the granted-location path was verified with a simulated position.
- The Expo dev-menu floating gear overlays the top-right "Filtri" button in
  development builds; drag it aside or use a release build when testing.
- `CI=1 npx expo start` disables Metro's file watcher: after JS edits the
  served bundle stays stale until Metro is restarted with `--clear`.
- Agent/automation procedure (boot AVD, build dev client, adb-drive UI,
  screenshots): `.agents/skills/android-visual-pass/SKILL.md`.

## Not yet covered (M1 follow-up)
- Real email delivery for signup verification (token sender is a local stub).
