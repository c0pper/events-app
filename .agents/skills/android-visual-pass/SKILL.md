---
name: android-visual-pass
description: On-screen verification of the Expo mobile app on an Android emulator — boot the AVD, build/install the dev client, drive the UI with adb, and read screenshots. Use when a mobile change needs visual/interaction proof, when asked whether the app works on a device or emulator, or before claiming UI work is done without a physical phone.
---

# Android visual pass

Prove mobile behaviour on screen when no physical device is available. The app
is `apps/mobile` (Expo SDK 58, `@rnmapbox/maps`). A pass means screenshots you
have read and backend side effects you have confirmed — not "the build
succeeded".

## Preconditions

- `apps/mobile/.env.local` has `EXPO_PUBLIC_MAPBOX_TOKEN` (public `pk.…`).
  Without it the app renders a setup fallback instead of the map: ask the user
  for a token rather than inventing one.
- The local API is seeded and running (root `README.md`, "Local development").
- No `MAPBOX_DOWNLOADS_TOKEN` is needed: rnmapbox 10.3 / Mapbox 11.33 resolves
  from Mapbox's Maven repo anonymously.
- Android SDK at `~/Android/Sdk` with `platform-tools`, `emulator`,
  `platforms;android-37.0`, `build-tools;37.0.0`, `ndk;27.1.12297006`,
  `system-images;android-36;google_apis;x86_64`. If missing, install
  `cmdline-tools` from dl.google.com and those packages with `sdkmanager`.
  One-time AVD creation:
  `echo no | avdmanager create avd -n events_pixel -k "system-images;android-36;google_apis;x86_64" -d pixel_6`

## Steps

1. **Boot an emulator** — skip if `adb devices` already lists an online
   device. Use `-gpu host` (Mapbox Standard style renders a black map on
   SwiftShader) and `-no-passive-gps` (headless `geo fix`), and pick the serial
   explicitly: a stale `emulator-5554 offline` ghost is common.
   ```bash
   export ANDROID_HOME=$HOME/Android/Sdk
   export PATH=$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH
   export ANDROID_SERIAL=emulator-5556   # the serial that shows "device"
   emulator -avd events_pixel -no-window -gpu host -no-audio -no-boot-anim \
     -no-snapshot -memory 4096 -cores 4 -no-passive-gps &
   until [ "$(adb -s "$ANDROID_SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 4; done
   ```
   Done when `getprop sys.boot_completed` prints `1`.

2. **Build and install the dev client** — only when native dependencies
   changed or no APK is installed. Adding native deps (`expo-secure-store`,
   `react-native-safe-area-context`, …) requires this; a JS-only edit does not.
   ```bash
   cd apps/mobile
   npx expo prebuild --platform android --no-install   # only if app config/plugins changed
   (cd android && ./gradlew assembleDebug --console=plain)
   adb -s "$ANDROID_SERIAL" install -r android/app/build/outputs/apk/debug/app-debug.apk
   ```
   Done when install prints `Success`.

3. **Start Metro** with the env inlined at bundle time (from `.env.local`):
   ```bash
   cd apps/mobile && npx expo start --port 8081 --clear
   ```
   Done when `curl -s http://localhost:8081/status` returns
   `packager-status:running`.
   - `CI=1` disables Metro's file watcher: after editing JS the served bundle
     stays stale until Metro restarts with `--clear`. Before blaming the app,
     confirm your change is in the served bundle:
     `curl -s "http://localhost:8081/index.bundle?platform=android&dev=true" | grep <marker>`.
   - Restarting: kill the PID listening on 8081 (`lsof -ti :8081 | xargs kill -9`),
     not just the parent shell — a child process can keep the port.

4. **Restore port forwards** — every adb daemon restart wipes them (watch for
   `daemon not running; starting now`):
   ```bash
   adb -s "$ANDROID_SERIAL" reverse tcp:8081 tcp:8081
   adb -s "$ANDROID_SERIAL" reverse tcp:8000 tcp:8123   # app default API port -> uvicorn port
   ```
   Done when `adb -s "$ANDROID_SERIAL" reverse --list` shows both.

5. **Launch the app**:
   ```bash
   adb -s "$ANDROID_SERIAL" shell am start -a android.intent.action.VIEW \
     -d "exp+events-mobile://expo-development-client/?url=http%3A%2F%2Flocalhost%3A8081"
   ```
   Done when `scripts/ui.py texts` lists app text (e.g. `Filtri`, `8 eventi`).
   A dev-launcher error screen names its cause: connection refused = reverse
   rule missing; unexpected end of stream = Metro not ready.

6. **Drive and verify** with `scripts/ui.py` (see Reference). Tap by text from a
   dump; never eyeball tap coordinates from scaled screenshots. View every
   `ui.py shot` PNG yourself.
   - First-run location dialog: `While using the app` is persistent;
     `Only this time` re-prompts next launch; its centre is not `While using`.
     Tap by text. A Google "Location Accuracy" dialog may follow — `Turn on`.
   - The Expo dev-menu gear overlays the top-right (`Filtri`); drag it aside
     first: `ui.py swipe 969 220 150 500 800`.
   - Done when every behaviour you will report was seen in a screenshot or dump
     and server-side claims were confirmed in the API access log or database.

7. **Clean up**: `adb -s "$ANDROID_SERIAL" emu kill`, stop Metro and uvicorn,
   delete temp screenshots.

## Reference

### `scripts/ui.py`

`python3 .agents/skills/android-visual-pass/scripts/ui.py <command>` — uses
`ANDROID_SERIAL` (or the single attached device) and resolves `adb` from
`ADB`, PATH, `~/Android/Sdk/platform-tools`, `~/Applications/platform-tools`.

```
texts                        visible texts and content-descs with tap centres
tap "Filtri"                 tap first node containing the text
tap --exact "Chiudi"         exact match
tapxy 540 220                raw coordinates
type "demo@example.com"      adb input text (spaces become %s)
key 4                        keyevent (4 = back; on the root screen it closes the app)
swipe 540 1850 540 900 600   drag (sheet handle, map pan, dev-menu gear)
shot /tmp/shot.png           screencap PNG
wait "Ordina: presto" 15     poll until the text appears
reverse 8000 8123            adb reverse device port -> host port
```

### Known emulator limitations

- **Location fix**: in the API 36 `google_apis` image the GMS fused provider
  returns no position (`getCurrentPositionAsync` → "Current location is
  unavailable"), even after `adb emu geo fix 14.2681 40.8518` (longitude
  first). The app settles into its fallback (Naples centre, `Tutta la
  regione`) — verify that. To verify the granted-location branch
  (auto 25 km + fly-to), temporarily return fixed coordinates from
  `useLocation`, check the chip/camera/radius, revert, and say in the report
  that it was simulated.
- **Edge-to-edge**: Android 15+ draws Modal content under the status bar; top
  controls need safe-area insets, not `statusBarTranslucent` tricks.
- **Dev-only overlay**: the Expo dev-menu gear is absent in release builds but
  present in every dev client. An element under it still appears in
  `ui.py texts` even when another element covers it — the dump lists covered
  nodes, so a tap at a "found" node can hit what is really on top.
- **State**: UI checks leave rows in the dev DB (`saved_events`,
  `followed_venues`, click aggregates); clean up or expect them.
