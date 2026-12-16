# Events mobile app (Expo)

Consumer-facing React Native app for Campania music-event discovery.

Current state: Expo SDK 58 TypeScript app with Mapbox native map setup and a smoke map centered on Naples.

## Mapbox setup

1. Copy `.env.example` to `.env.local`.
2. Set `EXPO_PUBLIC_MAPBOX_TOKEN` to a **public** Mapbox token (`pk.…`). Restrict it in the Mapbox dashboard where possible.
3. Because `@rnmapbox/maps` includes native code, Expo Go is not supported. Use a development build:
   ```bash
   npx expo prebuild --clean
   npx expo run:android   # or: npx expo run:ios
   ```
   Alternatively, use Expo Build/EAS to create a development build.
4. Start Metro with `npm start` and open it in the development build.

## Next M1 work
- Build map-first discovery UI with a list bottom sheet.
- Add date/area filters and event detail screen.
- Anonymous browsing + auth-gated save/follow.

## Commands
```bash
npm start
npm run android
npm run ios
npm run web
npx tsc --noEmit
npx expo-doctor
```
