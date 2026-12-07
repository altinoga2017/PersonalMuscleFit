# PersonalMuscleFit Native (alpha)
Native Kotlin / Compose + SceneView 2.3.0 (Filament). No WebView at runtime. Original web app stays at repository root.

## Build from repository root
1. Install JDK 17, Android SDK 35, Gradle 8.11.1, Node 22 and Python 3.
2. Run `npm install --prefix android/tools` and `cd android/tools && npx playwright install chromium && cd ../..`.
3. Start `python -m http.server 8000 --bind 127.0.0.1` in another terminal.
4. Run `node android/tools/export.mjs`. This generates 28 local GLBs (14 exercises, two appearances), validates their headers, skins and animation presence.
5. Run `gradle -p android :app:assembleDebug`. APK: android/app/build/outputs/apk/debug/app-debug.apk.
6. Install on a physical Android device. Validate each model, gestures, animation, lifecycle and offline use.

The exporter uses the original athlete.js rig and muscle tints, sampled at 30 Hz. Three.js and Chromium are build tools only. Existing CC0 athlete and MIT code notices apply (see root README). Animation equivalence and GPU performance still require device QA. The initial set counter uses local SharedPreferences, not Room; PWA history import, scrub/pause controls, diagnostics and release signing are not implemented yet. No network permission is requested. Debug APK is for testing only.
