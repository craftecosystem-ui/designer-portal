# Android app quality audit (designer-portal `android/`)

A dated snapshot of 2026-12-13, taken on `integration/release-dr` at `ff4bccd8` and written on the
`quality/android` branch after its fixes. Line numbers are those of the commit that adds this file.
The same audit of documentation-portal is in its own `docs/quality/android.md`; findings that span
both portals are written into both.

Yardstick: `engineering-practices` (science-behind-craft) and current Android practice. That covers
Compose state hoisting and stability, `remember` and `derivedStateOf`, effect keys, coroutine
scopes and dispatchers, lifecycle-aware collection, main-thread work, bitmaps, R8, accessibility
(labels and 48dp targets), tablet layouts and parity with the web client. Ministry and admin
surfaces are web-only by design and are not counted as gaps.

Out of scope for fixes, and reported only:
- the trace engine (`core-imaging`, `core-pipeline`, `core-export`, `core-models`, `core-vector`) and the app's trace screens;
- the data explorer (`explorer/`);
- every file pinned in a `shared/android-*.sha256` manifest (`questionnaire/data`, `questionnaire/ui`, `recording/` and `transcript/`, byte-identical in both portals);
- `build.gradle.kts`, the manifest and the R8 rules, which the Android performance lane owns.

## How it was measured

There is no Android SDK on the audit machine, so the app module was not compiled locally. The
evidence below is static.

| Check | Method | Result |
|---|---|---|
| Compiler warnings | `w:` lines of five recent green "Android build" runs on sibling branches (Kotlin compiles incrementally, so each run lists only the files it recompiled), each re-located in this tree | about 100 in `app/src/main`: 51 unnecessary `!!`, 30 unnecessary `?.`, 6 Elvis that never takes the right side, 3 redundant `else`, plus the deprecations in M-9 |
| Unused imports | every non-wildcard import whose simple name never appears again in its file; operator names (`getValue`, `setValue`, `componentN`, `plus` and so on) never counted | 297 found; 225 removed (F-1), 72 left in excluded trees (L-12) |
| Dead private declarations | every `private` function, property, class or object whose name occurs nowhere else in its file, repeated after each removal | 7, all removed (F-1) |
| Accessibility | every icon button and FAB, checked for a label (`contentDescription`, a `Text` child or `semantics`) and for a size under 48dp; every `contentDescription = null` near a click handler read by hand | 1 unlabelled control, fixed (F-2); 4 small targets outside the explorer (M-8) |
| Size | line counts per file; length of every `@Composable` body | see H-2 |
| Patterns | counts of `runCatching`, `catch`, `collectAsState`, `LaunchedEffect(Unit)`, `Color(0x…)`, `Text("…")`, `BitmapFactory`, `recycle()`, `Dispatchers.IO`, `screenWidthDp`, reflection | quoted in the findings |
| Cross-portal | every Kotlin file outside the manifest trees compared with its documentation-portal twin after replacing the package name | 42 identical, 60 more at least 80% identical (H-3) |
| Source-text tests | for each changed file, every string literal of every test that names it: was it in the file before the change and gone after? | none |

## Findings, ranked

Severity: **High** is a security gap or a cost paid on every change. **Medium** has a concrete
consequence for users, privacy or the merge of the two portals. **Low** is hygiene.

| # | Severity | Where | Finding | Status |
|---|---|---|---|---|
| H-1 | High | `android/app/src/main/java/com/designprototype/workshop/data/TokenStore.kt:41-57` | `setToken` stores the session token in plain `SharedPreferences` (`KEY_TOKEN`, line 52) whenever `KeystoreTokenSealer.seal` returns null. That happens when the Keystore is unavailable or the key cannot be created (`seal`, line 112). The fallback is silent, and `getToken` (line 21) keeps reading the plain key. | Fixed on `fix/android-findings` (8d5b28f8). The token is never written unsealed: when the Keystore cannot seal it, it is held in memory for this process only and the banner stack says the sign-in ends when the app closes; a token an older build left in the clear is sealed, or moved to memory and deleted from disk, on first read; sign-out and expiry clear every copy. `TokenStoreSealingTest` now pins that rule. |
| H-2 | High | `MainActivity.kt` (15,671 lines) | `MainActivity.kt` holds 114 composables and much of the app. `HomeScreen` alone is 1,516 lines (`MainActivity.kt:1931`), `ArtisanForm` 677 (`:7140`) and `ProcessForm` 570 (`:9182`). Across the app, 127 of 1,108 composables exceed 150 lines and 44 exceed 300. Others over 500 lines: `ui/designworkshop/StageScreen.kt` `StageScreenBody` (870), `ui/questionnaires/QuestionnaireDetailScreen.kt` (695), `ui/designworkshop/DesignerProfileScreen.kt` (666), `ui/designworkshop/WorkshopListScreen.kt` (571). Every change to any screen touches the same file, and the compiler recompiles all of it. | Open. A split by screen into `ui/<feature>/` files is a restructuring with its own review; the record forms are the natural first cut. |
| H-3 | High | 102 files in both portals | Outside the manifest-synced trees, 42 Kotlin files are byte-identical to their documentation-portal twins once the package is renamed (6,417 lines). The largest: `data/Naming.kt` (608), `data/ScanDispatch.kt`, `data/CraftCatalogueCache.kt`, `ui/IndiaOutline.kt`, `ui/CraftPicker.kt`, `ui/CoverageMapCanvas.kt`. Another 60 are at least 80% identical line by line. Among them: `ui/designworkshop/RichTextOps.kt` (976 lines, 0.99) and `RichTextToolbar.kt` (1.00) against documentation-portal's `ui/richtext/`, `ui/IslandBottomNav.kt` (1.00), `ui/AppSearch.kt`, `ui/ApiKeysScreen.kt`, `ui/DateTimeFields.kt`, `data/TokenStore.kt` (0.96) and `ui/MapScreen.kt` (0.95). The two `MainActivity.kt` files share 181 top-level function names. Nothing keeps these copies equal, so a fix in one portal silently misses the other. | Partly fixed on `fix/android-findings` (c689dea9). `shared/android-common.sha256` pins the 54 files that are now the same (11 converged first), kept equal by `scripts/sync_common.py`. The rest differ for real reasons (the repository class, portal identity, designer-portal-only features) or need a feature port; they are listed in the lane report. |
| M-4 | Medium | 1,427 `runCatching` blocks; e.g. `MainActivity.kt:2164`; filter at `MainActivity.kt:2064` and `:2072` | `runCatching` around a suspend call also catches `CancellationException`. When a screen leaves composition mid-request, its `onFailure` runs and reports an error. The app hides this by matching the words "left the composition" and "was cancelled" in the message text, in both `showMessage` and `showError`. That is fragile, and it is written twice. | Fixed on `fix/android-findings` (86e118ab). `attempt { }` (`data/Attempt.kt`) rethrows `CancellationException` and replaces `runCatching` across the app outside `explorer/`; `runCatching` stays only where a block awaits another job's `Deferred` or a camera future. The message-text filter is gone. |
| M-5 | Medium | whole app | There is no `ViewModel`. State lives in composables (`remember`/`rememberSaveable`) and survives a configuration change only where it is saveable. There are 32 `collectAsState()` calls and no `collectAsStateWithLifecycle`, although `lifecycle-runtime-compose` is already a dependency (`android/app/build.gradle.kts:200`). So flows keep being collected while the app is in the background. | Open. Moving `collectAsState()` to `collectAsStateWithLifecycle()` is mechanical. Screen state holders are part of the H-2 split. |
| M-6 | Medium | `data/BackgroundSync.kt` | Background sync used `JobScheduler` here and WorkManager in documentation-portal. The two portals therefore retried, backed off and survived reboots differently for the same outbox. | Fixed. Both portals now drain the outbox in a `JobScheduler` job service: the shared `data/BackgroundSync.kt` (`DrainJobService`) owns scheduling, the one-pass-at-a-time rule and the job's lifecycle, and each portal's `data/OutboxSyncJobService.kt` holds its pass. WorkManager was not the common ground: it can run a worker in the app's own process with no job behind it (its in-process scheduler, also after the reschedule it runs when the app is swiped from Recents), and Android froze the Field app's worker there mid-transfer. WorkManager stays for downloads and notification sync. |
| M-7 | Medium | `android/app/src/main/AndroidManifest.xml:30`, `:35`; `res/xml/data_extraction_rules.xml`; `android/app/build.gradle.kts:70` | `allowBackup="true"` and `largeHeap="true"`. The auth preferences, read cache, staged objects and outbox are excluded from backup. Interview recordings are not: `recording/RecordingDraft.kt:40` writes them to `questionnaire-recordings/`, so they go to the person's cloud backup and to device transfer. The MapTiler key is a literal `buildConfigField` in `build.gradle.kts` rather than a Gradle property or CI secret. | Report only: the manifest, backup rules and build file belong to the Android performance lane. |
| M-8 | Medium | `ui/designworkshop/StageIndexScreen.kt:787` (28dp), `ui/ProviderOrderPanel.kt:521` (40dp), `ui/DataUnifiedSearch.kt:316` (44dp); 6 more at 44dp in `explorer/ui/` | Icon buttons smaller than the 48dp touch target. | Open. Each is a layout change and needs a Design fidelity screenshot; the explorer ones belong to that lane. |
| M-9 | Medium | `ui/questionnaires/QuestionnaireTranscriptDocument.kt:53`; `ui/designworkshop/DwPhotoMeasureField.kt:1456`, `:1459`; `ui/designworkshop/DwSketchRectifyField.kt:874`, `:877` | Deprecated APIs still in use: `LocalClipboardManager` (use `LocalClipboard`, which is suspend-based) and `Icons.Filled.KeyboardArrowLeft`/`Right` (use the `AutoMirrored` icons, which flip in right-to-left layouts). The last `BasicTextField(TextFieldValue)` is gone (F-3). | Open. |
| M-10 | Medium | whole app | There are no tablet layouts beyond the dashboard's two-column breakpoint (`MainActivity.kt:4051`, 840dp). There is no `WindowSizeClass` or `currentWindowAdaptiveInfo`; the other 7 `screenWidthDp` reads are ad hoc. Forms and lists stretch to the full width of a tablet. | Open. |
| L-11 | Low | `app/src/main` | About 100 compiler warnings (see "How it was measured"). The densest files are `data/WorkshopRepository.kt` and the record forms in `MainActivity.kt`, where `!!` sits on values that are already non-null. | Open. Each is a one-token change, but the list comes from other branches' logs. It is safest done against one full `compileDebugKotlin` log of this tree. |
| L-12 | Low | `explorer/` (59), `questionnaire/ui/` (11), trace screens (2) | Unused imports left in trees this lane may not edit. The `questionnaire/ui` ones must be removed in both portals and their manifest regenerated with `scripts/questionnaire_android.py`. | Open. |
| L-13 | Low | 0 `stringResource`, 1,498 `Text("…")` | Every user-facing string is a literal in code, so the app has no localisation path, and copy shared with the web lives in two places. `shared/strings/transcript.json` shows the pattern that works. | Open. |
| L-14 | Low | `ui/designworkshop/DesignReviewScreen.kt` (27 `.sp`), `DwPhotoMeasureField.kt` (18), `WorkshopCodesScreen.kt` (17), `DwAiVerbReviewSheet.kt` (16); `Color(0x…)` in `ui/aadhaar/AadhaarVerification.kt` (6), `ui/DataUnifiedSearch.kt` (5), `ui/StatusBanners.kt` (4) | Type sizes and colours written as literals outside `ui/Theme.kt`, so they ignore the theme and dark mode. (`ui/OidcProviderMarks.kt` holds brand colours, which is correct.) | Open. |
| L-15 | Low | `ui/designworkshop/DwMediaCapture.kt:693`, `ui/OfflineOutboxTray.kt:709`, `ui/designworkshop/DwMediaCarousel.kt:191`; resolvers at `ui/designworkshop/DwStagePreview.kt:191`, `ui/designworkshop/ReportScreen.kt:619` | `File.exists()` and `isFile` run on the main thread, either in composition or in resolvers that composition calls. Each is one `stat`, but on a slow card it runs once per row. | Open. Use `produceState` on `Dispatchers.IO`. |
| L-16 | Low | `MainActivity.kt:7059`, `:7063`, `:8368` | Raw control characters (U+0001 and U+0000) inside string literals, used as field separators. They are invisible in review and make text tools treat the file as binary. | Open. Write them as `\u0001` and `\u0000`; the strings are unchanged. |
| L-17 | Low | `ui/LocationCapture.kt:301`, `:303`; `ui/DwQrLiveScanner.kt:612` | Exceptions swallowed silently. In `LocationCapture` the body is a bare `Unit` left over from removing comments; the scanner's frame analyser drops any `Throwable`. The reasons are sound (a revoked permission, a missing provider, one bad frame), but nothing records them. `ui/designworkshop/StageScreen.kt:1241` and `ui/designworkshop/DwRankableList.kt:119` show the right shape: rethrow `CancellationException`, then ignore. | Open. |
| L-18 | Low | `ui/SearchableSelect.kt:675` | A `LazyColumn` `items` call with no `key`. Scroll position and item state follow the index when the filter changes. | Open. |
| I-19 | Info | `android/app/proguard-rules.pro` | The release build is minified and shrunk. No reflection was found in app code (`Class.forName`, `getDeclared*` or `newInstance`). Serialization relies on the rules the library ships. | Nothing to do. |
| I-20 | Info | parity with the web client | Ministry and admin surfaces (`annual-plan`, `sanction-orders`, `ministry-dashboard`, `ministry-exports`, `officers`, `design-workshop-approvals`) are web-only by design. The weekly digest page (`frontend/app/(protected)/digest/[id]`) has no Android reader; the app only offers the on/off switch (`data/WeeklyDigestPreference.kt`). The web guide corresponds to the app's walkthrough. | Recorded. |

What is already right: decoded bitmaps are recycled (16 `recycle()` calls, all in decode paths);
disk and network work sits on `Dispatchers.IO` (219 call sites); there is no `GlobalScope`.
Cleartext traffic is off behind a network security config. Location and recorder listeners are
removed on dispose or cancellation.

## Fixed on `quality/android`

| # | Commit | What |
|---|---|---|
| F-1 | `7740f56f` | Removed 225 imports nothing in their files uses, across 78 files, and 7 private declarations nothing calls: `AttachedUploadsCard`, `questionnaireClipBaseName`, `moveIds`, `SAVED_CONFIRM_MS`, the private `UserDto.canManageDesignerRoster` extension (the app uses `FieldPermissions.canManageDesignerRoster`), `WorkshopDraftStore.draftFile` and `ReportScreen.visibleFields`. These are deletions only. |
| F-2 | `97f1bccd` | Each thumbnail in the media carousel strip (`ui/designworkshop/DwMediaCarousel.kt:206`) was a clickable image with no label. It now names itself as, for example, "photograph 2 of 5". |
| F-3 | `04bd8c95` | The rich text editor moved to the `TextFieldState` text field (next section). |

## The rich text editor on `TextFieldState`

`ui/designworkshop/RichTextEditor.kt` was the app's last caller of
`BasicTextField(value: TextFieldValue, onValueChange)`, which Compose Foundation 1.13.1
(compose BOM 2026.12.00) deprecates.

**How it works now.**
- Each block keeps a `BlockField`: a `TextFieldState`, the last text and selection the editor knows about (`seen`), and the styled text last shown (`shown`).
- User edits reach the document through two paths:
  - **An `InputTransformation`**, which runs synchronously for every user change to text or selection, as `onValueChange` did. It diffs against `seen` and calls the same `onTextEdit` and `onSelectionChanged` handlers as before.
  - **A `snapshotFlow` observer on the state**, which catches changes that bypass input transformations. The case that matters is the field's own Ctrl+Z, which Foundation applies with `editWithNoSideEffects`.

  Both paths go through `BlockField.userChange`, so a change is reported once.
- Programmatic updates (`BlockField.show`) set `seen` first, so they are never reported back as edits.
- The block's marks are drawn by one `OutputTransformation` per block, which reads the styled text from a snapshot property set in a `SideEffect`. It is one instance for the block's lifetime for a reason. A new transformation per keystroke would rebuild `TransformedTextFieldState`, and Foundation restarts the input session when that changes. That would break IME composition, autocorrect and transliteration keyboards.

**Behaviour kept.**
- The document model, undo and redo, input rules, list indentation and Enter, Backspace and Tab handling.
- Dictation, image blocks and the callbacks `onChange`, `onMessage` and `onError`.
- A mark toggled on a selected range still collapses the visible selection to the caret.
- No sync happens while the IME is composing.

**Behaviour changed, deliberately.**
- The first keystroke after an undo, a redo or an outside value change is no longer dropped. Before, `fieldValues.clear()` left the field with no previous value, so that keystroke was taken for a cursor move and never reached the document.
- Marks stay drawn while the IME composes a word; before, the block went plain until the word was committed.

**Risks.**
- An IME change to the composing region alone is no longer reported as a selection change. This matters only if the document's selection had drifted from the field's.
- Programmatic re-shows now enter the field's own undo history, so a hardware Ctrl+Z can step through them. The toolbar's undo is separate and unchanged.
- The styled drawing relies on `ComposeFoundationFlags.isBasicTextFieldStyledTextEnabled`, which defaults to true. With it off, `addStyle` from an output transformation still works through the older path.
- No test types into the editor. `QuestionnaireSessionUiTest.anAnswerIsWrittenInTheRichAnswerBox` runs only in the emulator workflow, and only proves that focus brings up the toolbar.

**Verified so far.** The new declarations and the block row were compiled verbatim, with no
warnings, in a scratch JVM project. It used `foundation-jvmstubs` 1.13.1 and the Kotlin and Compose
compiler plugins 2.5.0. The app module itself was not compiled.

## What proves it on CI

Pushing `quality/android` runs nothing. Two workflows prove it, through a pull request that touches
`android/**` or a manual dispatch:
- **"Android build"** (`.github/workflows/android-build.yml`, job `build`): the steps "Compile Kotlin (debug)" (`:app:compileDebugKotlin`), "Unit tests" (`:app:testDebugUnitTest` and the core modules) and "Assemble the debug APK and the production journey" (`:app:assembleDebug :e2e:assembleDebug`, so a change to the journey in `android/e2e` compiles on the pull request).
- **"Android emulator"** (`.github/workflows/android-emulator.yml`): dispatched with `device-tests` set to `com.designprototype.workshop.questionnaire.QuestionnaireSessionUiTest`, it runs the one instrumented test that opens the editor.

## How this document is kept true

This is a snapshot, not a living register. When a finding is fixed, mark its row with the commit
in the same change. To refresh the whole audit, re-run the checks in "How it was measured" on a
clean tree; the counts are only valid for the commit named at the top. Line numbers rot, so prefer
the symbol names given in each row.
