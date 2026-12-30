# Android bindings: designer-portal

The project-specific half of `android-practices`. The rules are in the skill and are the same in
both portals; the facts below are this app's. The sibling file in documentation-portal has the
same sections. Review it when a module, a Gradle file or an Android workflow changes.

Last reviewed: 2026-12-12.

## The app

| | |
|---|---|
| Gradle root | `android/`, project `DesignPrototypeWorkshopAndroid` |
| Application id and package | `com.designprototype.workshop` |
| Source root | `android/app/src/main/java/com/designprototype/workshop/` |
| SDK levels | `minSdk` 26, `targetSdk` 37, set in `android/app/build.gradle.kts` |
| Plugins and Kotlin | `android/build.gradle.kts` |
| Libraries and the Compose BOM | `android/app/build.gradle.kts` (there is no version catalogue) |
| Version name and code | `appVersionName` and `appVersionCode` in `android/app/build.gradle.kts`; the last published pair in `android/last-published.json` |
| API base URL | `DEFAULT_API_BASE_URL` in `android/app/build.gradle.kts`; a developer override in the ignored `android/local.properties` |

## Modules and packages

```
android/app/                    the app
  .../workshop/MainActivity.kt  the activity, navigation (a sealed Screen) and many legacy screens
  .../workshop/data/            API interfaces, DTOs (ApiModels.kt), WorkshopRepository, stores,
                                the outbox (Offline.kt), sync, pure rules; Dw* files are the
                                design-workshop feature
  .../workshop/ui/              shared controls and screens; designworkshop/, questionnaires/,
                                aadhaar/ hold one feature each
  .../workshop/report/          the on-device report writers (DocxWriter, PdfWriter, ReportModel)
  .../workshop/questionnaire/   shared tree: data/, ui/, and portal/ for this app's wiring
  .../workshop/recording/       shared tree: the recorder and its foreground service
  .../workshop/transcript/      shared tree: data/, ui/, portal/
  .../workshop/explorer/        shared tree: the Data screen; data/, ui/, portal/
android/core-imaging/           trace engine, pure Kotlin (package com.offlinetracer.imaging)
android/core-vector/            trace engine, depends on core-imaging
android/core-export/            trace engine, depends on core-imaging and core-vector
android/core-pipeline/          trace engine, exposes the three above
android/core-models/            trace engine's learned models, exposes imaging and pipeline
```

The shared trees are edited here and copied to documentation-portal by `scripts/sync_questionnaire.py`
(which carries the Android questionnaire and recording trees), `scripts/transcript_android.py`,
`scripts/explorer_android.py` and `scripts/sync_trace_engine.py`. Their manifests are
`shared/android-questionnaire.sha256`, `shared/android-transcript.sha256`,
`shared/android-explorer.sha256` and `shared/trace-engine.sha256`. Single files outside those trees
that are the same in both portals are listed in `shared/android-common.sha256` and copied by
`scripts/sync_common.py --manifest shared/android-common.sha256 --to ../documentation-portal`.

## Where the shared pieces are

| Need | Home (under the source root unless a path is given) |
|---|---|
| The API client and its interceptors | `data/ApiClient.kt`, `data/RequestGate.kt` |
| The session token, sealed with the Keystore | `data/TokenStore.kt` |
| Sealing regulated identity data | `data/AadhaarAtRest.kt` |
| The app-wide coroutine scope | `data/AppScope.kt` |
| Capturing a failure without swallowing cancellation | `data/Attempt.kt` |
| The offline outbox and connectivity | `data/Offline.kt` |
| Whether the server answers | `data/ServerReachability.kt` |
| Offline read cache | `data/ReadCache.kt` |
| Atomic file writes | `questionnaire/data/AtomicFiles.kt` |
| Generated names | `data/Naming.kt`, and the `naming` skill |
| Sampled image decoding | `data/ImageQualityDecode.kt` |
| Theme, colours, type | `ui/Theme.kt` |
| The shared button row and its compact width | `ui/ActionRow.kt` |
| The bottom navigation island | `ui/IslandBottomNav.kt` |
| The form controls (toggle, select, calendar, code field) | `ui/AppToggle.kt`, `ui/SearchableSelect.kt`, `ui/CalendarField.kt`, `ui/OtpCodeField.kt` |

## Background work, as used here

| Work | Mechanism | Code |
|---|---|---|
| Outbox, notifications and induction sync | `JobScheduler`: a persisted periodic job and a "soon" job with backoff, one pass at a time, the pass running only while its job is bound | `data/BackgroundSync.kt` (shared), `data/OutboxSyncJobService.kt` |
| Data screen downloads | WorkManager `CoroutineWorker` in the foreground, type `dataSync` | `explorer/data/ExplorerWorker.kt` |
| Recording | a foreground service, type `microphone` | `recording/RecordingService.kt` |
| Audio playback | a Media3 session service | `ExplorerAudioService` in `explorer/data/ExplorerAudio.kt` |

Both portals sync in the same `JobScheduler` job service. New sync work joins the pass in
`OutboxSyncJobService`; new long transfers follow `ExplorerWorker`. See
`docs/ANDROID_BACKGROUND_DOWNLOADS.md` and `docs/ANDROID_OFFLINE_AUDIT.md`.

## Release build and R8

- `release` has `isMinifyEnabled` and `isShrinkResources` on, with
  `android/app/proguard-rules.pro` and `-dontoptimize`: R8 shrinks and renames, and does not
  optimise.
- The rules file keeps: our `@Serializable` types, the Retrofit interfaces, ML Kit's registrars,
  the sherpa-onnx and LiteRT-LM bindings, Credential Manager's Play Services provider, the Google
  ID types, anyascii and ONNX Runtime.
- R8 writes what it removed and kept beside the mapping under
  `android/app/build/outputs/mapping/release/`.
- Release ships `arm64-v8a` and `armeabi-v7a` only.
- Measurements and their history: `docs/R8-MEASUREMENT.md`.
- The TinyASR engine brings its own keep rules in its AAR.
- The folder `speech/` is shared with documentation-portal: edit it in designer-portal and carry it over with
  `scripts/sync_common.py --manifest shared/android-speech.sha256`.
- Vendored binaries are fetched by `scripts/ci/fetch_sherpa_aar.sh` and
  `scripts/ci/fetch_trace_runtime.sh` into `android/app/libs`.

## Tests and CI

| What | Where | Runs in |
|---|---|---|
| JVM tests of the app | `android/app/src/test/` | `:app:testDebugUnitTest`, the Android build workflow |
| JVM tests of the trace engine | `android/core-*/src/test/` | `:core-imaging:test :core-vector:test :core-pipeline:test :core-export:test :core-models:test`, the same workflow |
| Instrumented tests | `android/app/src/androidTest/` | `:app:connectedDebugAndroidTest`, the emulator workflow |
| Parity vectors | files under `shared/`, and `android/app/src/test/resources/` | the JVM tests, against the other portal's checkout |

| Workflow | File | Trigger |
|---|---|---|
| Android build | `.github/workflows/android-build.yml` | pull requests touching `android/`, and after the frontend deploy: compile, JVM tests, lint (advisory), debug APK |
| Android instrumented tests | `.github/workflows/android-emulator.yml` | by dispatch: named JVM or device classes, the full instrumented suite in 2 shards, the take-interview flow on a phone and a tablet |
| Design fidelity | `.github/workflows/design-fidelity.yml` | Android screens at board size, phone and tablet |
| Publish Android release | `.github/workflows/publish-android.yml` | a version tag: the signed release APK, after the backend for that commit is live |

There is no Robolectric dependency and no local Android SDK. Dispatch the emulator workflow with
`unit-tests` or `device-tests` to run only the classes a change touches.

## Layout breakpoints in use

Compact below 600 dp (`ACTION_ROW_COMPACT_WIDTH` in `ui/ActionRow.kt`, the questionnaire and
transcript screens); two panes from 840 dp (the Data screen). The emulator and fidelity jobs run
a phone and a tablet.

## Where this app does not yet meet the rules

Known gaps. New code follows the rule; it does not copy the gap.

| Rule | State on 2026-12-12 |
|---|---|
| `MainActivity.kt` does not grow | 15,831 lines with about 119 top-level composables; `data/WorkshopRepository.kt` is 5,598 lines; 131 of 554 Kotlin files in the app exceed 400 lines |
| Collect flows with the lifecycle | no `collectAsStateWithLifecycle` anywhere; 12 files call `collectAsState()` |
| Screen state survives process death | no `ViewModel`; state is `remember` (165 files) with `rememberSaveable` in 23 |
| Stable list keys | 19 keyed uses across 22 files with lazy lists |
| `reportFullyDrawn()` | not called |
| Baseline Profile | none: no profile module, no `profileinstaller` dependency |
| Optimised release | R8 optimisation is off (`-dontoptimize`) |
| `largeHeap` is not a budget | `android:largeHeap="true"` in the manifest |
| Never backed up | `android:allowBackup="true"`; what is excluded is in `android/app/src/main/res/xml/data_extraction_rules.xml` and `backup_rules.xml` |
| Build configuration holds no key | the MapTiler key is a literal in `android/app/build.gradle.kts` |
| One background mechanism | sync is `JobScheduler` here and WorkManager in documentation-portal |
| One atomic-write helper | here it lives in the shared tree (`questionnaire/data/AtomicFiles.kt`); `data/Offline.kt` has its own move |
| Lint gates | `:app:lintDebug` is advisory |
| Capture failures with `attempt { }` | the shared `explorer/` tree still uses `runCatching`; it is edited in its own lane |
| Release build tested | the instrumented suite runs the debug build only; no CI job launches the shrunk release on a device |

## How this file is kept true

| What | Kept true by |
|---|---|
| Modules, tasks and job names | `android/settings.gradle.kts`, `.github/workflows/android-build.yml` and `.github/workflows/android-emulator.yml`, read when this file is reviewed |
| The keep rules | `android/app/proguard-rules.pro` |
| The gaps table | re-counted when it is reviewed; a row is removed when the gap is closed |

Re-read it when a module is added, a background mechanism changes, or the release build type changes.
