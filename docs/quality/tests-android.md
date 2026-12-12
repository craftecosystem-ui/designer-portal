# Android tests: the 2026-12-13 prune

The owner's order: "delete all the useless tests right now", then "be absolutely brutal with the tests. Remove anything and everything that is not absolutely required." This file records what that did to the Android tests of designer-portal: unit, Robolectric, instrumented and the trace engine modules.

A test stays only if its failure would mean a user-visible bug, lost data or a security or privacy hole that no other remaining test would catch. The kept categories, numbered as in the reasons below:

- **K1** security, auth, roles, privacy, two-step sign-in, Aadhaar (flags off by default, never at rest in clear).
- **K2** data integrity: the offline queue and outbox, idempotency, drafts and journals, uploads, media keys, exports.
- **K3** client and server contracts: request and response shapes, and the `shared/` contract and vector files both clients read.
- **K4** the trace engine: one conformance set plus parity with the web engine, and nothing that repeats their expectations.
- **K5** critical journeys: one happy path and the key failure path each.
- **K6** a regression that shipped, where nothing else covers it.
- **K7** the owner's static rules (naming). `scripts/tools/strip_comments.py --check` already enforces no comments in CI.
- **K8** design-fidelity board screenshots for approved boards, without duplicate shots.

Everything else went: assertions on source text (a test that reads a `.kt`, `.xml`, `.ts`, `.tsx` or `.py` file as a string and checks substrings), copy and wording, colours, layout and type scale, framework behaviour, trivial mappings, exhaustive variants, mock-only tests, dead code, device probes that only log numbers, and duplicates.

## Counts

`@Test` annotations, counted anywhere on a line, in the base commit and after this branch.

| Area | Files before | Tests before | Files after | Tests after |
|---|---:|---:|---:|---:|
| app JVM unit (src/test) | 479 | 4696 | 352 | 1230 |
| app instrumented (src/androidTest) | 84 | 428 | 39 | 150 |
| trace engine modules (core-*) | 60 | 815 | 22 | 55 |
| **all Android tests** | 623 | 5939 | 413 | 1435 |

210 files were deleted and 348 trimmed. Every change only removes lines; no kept test was edited.

## Source-text tests

Before the prune, 103 Android test files here read repository source (`.kt`, `.xml`, `.ts`, `.tsx`, `.py`) as text: 90 that read Kotlin, XML or web files directly and 13 more through helpers or backend files. Almost all were change detectors and went.

These guards still read source text and stay, because each is the only guard of a security, privacy or data-integrity rule or a cross-portal parity pin. Each is a candidate for a lint or detekt rule later; none was converted here.

- `data/ReportStoresAccountScopeTest.kt`: both report stores apply the per-account cache check (privacy).
- `explorer/ExplorerClientGuardsTest.kt`: other apps cannot bind the audio session, and media and bundle links ask first (security).
- `explorer/ExplorerNotificationIntentsTest.kt`: explicit, immutable pending intents and a non-exported file-action activity (security).
- `questionnaire/data/ConsentQueueOwnerTest.kt`: `flushConsents` holds another account's consents (privacy).
- `questionnaire/data/OutboxAadhaarAtRestTest.kt`: the outbox is excluded from every backup (Aadhaar at rest).
- `ui/RecordEditHistoryRedactionTest.kt`: `SERVER_MASKED_FIELDS` matches the backend's identity keys (Aadhaar in edit history).
- `ui/questionnaires/QuestionnaireDeleteRuleTest.kt`: `questionRemovalRetires`, the only guard against losing notes-only answers.
- `explorer/SharedExplorerTreeTest.kt` and `transcript/SharedTranscriptTreeTest.kt`: the shared-tree manifests and the copy in documentation-portal (CI does not run `explorer_android.py --check` or `transcript_android.py --check`).
- `data/StandardValuesParityTest.kt` and `transcript/SpokenLanguagesTest.kt`: the Kotlin lists equal the server's and the web's files.

The owner's banned-API rules keep one guard each, cut to the ban itself; together they are the first candidates for a single lint rule:

- `ui/FormPrimitivesRuleTest.kt`: no bare Material `Switch`, no ON/OFF wording for a setting, every date field is the `CalendarField`.
- `ui/StaticControlsSourceTest.kt`: no animated Material radio button or switch outside `FieldRadioButton` and `FieldSwitch`.
- `ui/StaticCheckboxSourceTest.kt`: no animated Material checkbox outside `FieldCheckbox`.
- `ui/ProgressIndicatorSourceTest.kt`: no direct Material progress indicator outside `FieldProgress`.

## How the change was kept safe without an Android SDK

- Every edit is a deletion. A string-aware brace check passes on every remaining test file, no removed import or declaration is still referenced, and no annotation is left without its declaration.
- No deleted file defined a helper that a remaining test uses. `QLiveSource.kt`, `data/InMemoryContext.kt`, both `QFeature` annotations, `FakeExplorerApi`, `FakeSessionTransport` and the androidTest shot boards stay.
- Every module still has tests, so no Gradle test task runs on helper-only sources.
- No test class named by a workflow was deleted. Trimmed workflow-named classes keep at least one test: `DwSchemaSkewRetryTest`, `RefusalSentenceTest`, `ToolSaveBodyTest`, `SpokenLanguagesTest`, `FilterSheetSwipeUiTest`, `HomeFabClearanceUiTest`, `SessionPlaceFieldUiTest`, `MaskedFieldsUiTest`, `TraceScaleShotsTest`, `ExplorerRealRetrofitTest` (named by documentation-portal's workflows). `ConformanceTest` and `ParityTest` are kept whole.
- `scripts/tools/trace_engine_pairing.py` still passes; `ConformanceTest`, `ExportConformanceTest`, `PresetsGoldenTest`, `ParityTest`, `BenchTest` and `ModelConformanceTest` stay.

## Shared trees and manifests

The explorer, questionnaire, recording and transcript trees (unit and instrumented) and the five `core-*` modules are the same code in both portals. They were pruned once here and copied to documentation-portal with `scripts/explorer_android.py`, `scripts/questionnaire_android.py`, `scripts/transcript_android.py` and `scripts/sync_trace_engine.py`, which rewrote `shared/android-explorer.sha256`, `shared/android-questionnaire.sha256`, `shared/android-transcript.sha256` and `shared/trace-engine.sha256` in both repositories.

## Files that listed tests

- `backend/tests/test_role_ladder_parity.py`: the mirror rows for `DesignWorkshopCardTest`, `DashboardTileParityTest`, `WalkthroughSurfaceTest` and `WalkthroughDecksTest` and the known-non-mirror row for `DwAdoptOfferScopeTest` are gone with their files.
- Docs that named a deleted file by path now say it was deleted and where it is in history: `AUDIT-2026-08-15.md`, `DECISION-mega-cards-and-group-colour.md`, `DECISION-qr-scanning-on-android.md`, `DEVICE-TIER-MEASUREMENT.md`, `DICTATION-LANGUAGE-PACK-MEASUREMENT.md`, `OPEN_FINDINGS.md`, `SKETCHES-PROTOTYPES-PARITY.md`.
- Narrative docs still name some deleted tests as history and were left as written: `ANDROID_BACKGROUND_DOWNLOADS.md`, the `ASR-*` and measurement records, `CI.md`, `COMPUTED_FINDINGS.md`, `QA_AUDIT.md`, `UX_AUDIT_2026-10-16.md`, `OPEN_FINDINGS.md`, `TRACE_ENGINE.md` (hashed by the trace engine sync) and `.claude/skills/field-repo-frontend/SKILL.md`.
- No workflow names a deleted test class. `android-emulator.yml` still stages files for the deleted ASR probes and reads their logcat tags; both steps are now inert.

## What now has no Android test

Deleted on purpose because the rules do not keep them, listed so nobody assumes otherwise:

- The device probes (`DwAsrEngineProbeTest`, `DwAsrIndicProbeTest`, `DwAsrModelTransferProbeTest`, `DwDeviceTierProbeTest`, `DwLanguagePackProbeTest`, `DwTier2RowProbeTest`, `DwTier2RuntimeProbeTest`, and the JVM `DwDownloadLiveProbeTest`). They measured and never failed; restore one from history (`ff4bccd8`) to re-measure. `DwTraceOrtProbeTest` stays with two tests because it asserts that the reduced ONNX Runtime runs the learned edge model on a device.
- Copy, labels, colours and type scale across the app, and dark and large-font duplicates of light board shots.
- The automatic page-corner guess in `core-imaging`, the engine's TIFF and BMP encoders and its project codec (not offered by either app), `Batch` and `runPreview` (no caller).

## App JVM unit tests

Paths are under `android/app/src/test/java/com/designprototype/workshop/`.

### Deleted (127)

- `DashboardTileParityTest.kt` (15): Parses MainActivity.kt and web page.tsx for tile copy, order, glyphs; its card gates are one-line delegations to canRunDesignWorkshops
- `data/AiModelCopyTest.kt` (1): Reads MainActivity.kt and asserts copy substrings and a model-name regex
- `data/DwDownloadLiveProbeTest.kt` (2): Env-gated live network probe (DW_LIVE_DOWNLOAD_PROBE) that downloads 71 MB from Hugging Face; skipped in CI, no workflow names it
- `data/DwInspectionClearanceTest.kt` (6): Two tests read Kotlin/TSX/Python source; the rest are UI enable/label copy for a clearance gate the server enforces (backend review_aids tests)
- `data/DwLanguagePackTest.kt` (32): Platform speech-pack state/offer/row UI rules and their sentences; no data, security or contract behaviour
- `data/DwLearnedModelsTest.kt` (10): Device gating, step labels, chip copy and a source-text test; learned-model behaviour is pinned by core-models ModelConformanceTest
- `data/DwMediaUploadProgressTest.kt` (13): Upload progress-bar throttling and percent clamping for the UI; not upload integrity
- `data/DwModelChoiceTest.kt` (32): On-device AI model fit heuristics over invented fixtures plus their sentences; UI advice, also covered by DwDeviceTierTest/DwTier2*Test
- `data/DwModelLanguagesTest.kt` (23): Offline-language coverage rows and summary-line wording; UI only
- `data/DwOverflowParityTest.kt` (4): Overflow/NaN wording of cost and market findings; DwAnalysisParityTest already runs inf/nan/1e308 cases from dw-analysis-cases.json
- `data/DwQrDecodeTest.kt` (9): Decodes with a test-local zxing reader (library behaviour); print-scan-parse is covered by DwQrLiveFrameTest (production decoder) and DwWorkshopCodesTest
- `data/DwRefusalSentenceTruthTest.kt` (4): Asserts refusal sentence wording; the drawn flag is covered by DwStageRefusalTest
- `data/DwSpeechCardProseTest.kt` (3): Word budgets and printouts of the Speech and AI card text
- `data/DwStageProgressTest.kt` (4): Progress caption wording and trivial percentage arithmetic
- `data/DwTier2GateTest.kt` (4): Three tests read .kt sources for wiring/gate names; the behaviour test duplicates DwTier2ModelsTest's download-gate test
- `data/InterviewDictationSubjectsTest.kt` (2): Trivial id/list normalisation; also imports qLiveSource without using it
- `data/QueuedAuthoringMessageTest.kt` (2): One copy check and one source-text check for removed comments
- `data/ReceivedQuestionnaireTest.kt` (7): Status and notice wording, a data-class flag with legacy decode, and a timestamp formatter
- `data/ReuploadReportKeptTest.kt` (1): One check of the upload tally wording
- `data/ServerReachabilityTest.kt` (3): Banner state counter for an unreachable server; no data or security effect
- `data/SyncOutboxPasswordGateTest.kt` (1): Checks a housekeeping latch under the password gate; gated sends are already kept by PasswordChangeRequiredTest
- `data/UserMessageTest.kt` (7): Error sentence wording for refusals and exceptions
- `DesignWorkshopCardTest.kt` (6): Card role set and card/menu-row agreement are kept in SearchRecordRoutingTest; the rest is copy and MainActivity source text
- `explorer/ExplorerFileRowGroupsTest.kt` (4): Groups file tiles into rows by pane width; layout only
- `explorer/ExplorerLinkServeTest.kt` (9): Link pending/consumed lifecycle, failure wording, media-type guess and Retrofit identity; UI plumbing and framework behaviour
- `explorer/ExplorerNavTest.kt` (5): Link view/tab parsing, pane width, video frame fit and resumed tab; UI only
- `explorer/ExplorerPartialToneTest.kt` (1): Job status tone and colour mapping
- `explorer/ExplorerPeaksLoadTest.kt` (3): Waveform load fallback and cancellation rethrow; internal UI helper
- `explorer/ExplorerPreflightTest.kt` (7): Download estimate sheet, speed blending and player clock text; UI arithmetic and copy
- `explorer/ExplorerProgressTest.kt` (11): Speed, time-left and progress wording, recent-file list, notification text; the workbook sniff is covered by ExplorerEngineTest's report-error test
- `explorer/ExplorerReportDefaultsTest.kt` (2): Report extras tick defaults and the extras parameter; option plumbing, not the export path
- `explorer/ExplorerTranscriptRowsTest.kt` (5): Transcript status mapping and count labels
- `explorer/ExplorerViewingTest.kt` (8): Key-value text layout, table column widths, sheet chips and pane widths
- `explorer/ReportFiltersTest.kt` (3): Report filter chips, status labels and the empty-filter warning wording
- `explorer/StraightTickSourceTest.kt` (3): Greps sources for tick glyphs and icon names
- `questionnaire/data/ListPagingTest.kt` (5): In-memory list page merging for the screens; UI state, not data
- `questionnaire/data/OutboxRevisionTest.kt` (2): Revision counter for screen refresh and a waiting count for the banner; UI plumbing
- `questionnaire/data/RecordingSortTest.kt` (2): Recordings sort parameter and order; sort cosmetics
- `questionnaire/SharedQuestionnaireTreeTest.kt` (4): Shared copy equality and templates are copy; enums and the tree manifest are enforced in CI by scripts/sync_questionnaire.py --check
- `questionnaire/ui/ArtisanRecordParityTest.kt` (1): Artisan timeline row wording against the design example
- `questionnaire/ui/ConflictAndCountsTest.kt` (5): Save pill tone, conflict row routing, review summary wording and status pill counts
- `questionnaire/ui/CoverageDotTest.kt` (5): Coverage dot tap targets, chooser label and preview fallback
- `questionnaire/ui/CoverageLoadTest.kt` (3): Coverage screen load state, error text and cancellation propagation
- `questionnaire/ui/QuestionnairePromptsTest.kt` (8): Prompt titles, bodies, buttons and coverage lines; one source scan for dismiss buttons
- `questionnaire/ui/ReleaseGapsTest.kt` (4): Names line, question count, day wording, status pill counts and review summary
- `questionnaire/ui/ScreenMemoryTest.kt` (3): Screen state memory on back navigation
- `questionnaire/ui/SectionFocusTest.kt` (3): Section focus key handling on the read view
- `questionnaire/ui/SessionCraftsScopeTest.kt` (3): Craft list merging and picker scope are UI; the session edit patch is covered by SessionV2FeaturesTest
- `questionnaire/ui/SessionOriginTest.kt` (2): Back navigation origin tracking
- `questionnaire/ui/SessionPlacePinTest.kt` (4): Place words and pin text are UI; the session edit patch is covered by SessionV2FeaturesTest
- `questionnaire/ui/SessionPlaceTest.kt` (2): Place wording and a source scan for PlaceFromDevice callers
- `questionnaire/ui/SessionScreenModelsTest.kt` (8): Section tiles, progress tallies, review lists, save pill and recorder labels
- `questionnaire/ui/SessionsListRulesTest.kt` (4): Session list row text, status pills, open-today and continue target
- `questionnaire/ui/TakesInPlaceTest.kt` (11): In-place take list titles, ordering, open keys and preview entries
- `report/ReportSettingsLedgerTest.kt` (9): STAGE_20_SETTINGS has no production reader (test-only ledger); the other tests assert warning and provenance wording
- `ui/AccessBarringCopyTest.kt` (4): Reads AccessRosterScreen.kt, access.py and the web page as text to pin dialog copy; REJECT ending sessions is a backend rule with backend tests.
- `ui/AccessRosterHeldSentenceTest.kt` (1): Trims and echoes one server sentence; no branching worth a test.
- `ui/AccountSignInCopyTest.kt` (5): Wording and date formatting of the account sign-in line.
- `ui/ActionRowToolbarTest.kt` (3): Toolbar cell widths plus a source-text check of DwReportSheets.kt.
- `ui/ApiKeysAccessTest.kt` (5): Classifies a 403 into a restricted card on screen; the server enforces the master-admin gate.
- `ui/AppNavigationBadgeTest.kt` (3): Which menu row wears a count badge; UI only, and AccessRosterNavTest badge checks went too.
- `ui/AppToggleTest.kt` (5): Enabled/busy toggle booleans and On/Off words.
- `ui/BannerClearanceTest.kt` (3): Banner height and page bottom reserve arithmetic.
- `ui/BrandTileContrastTest.kt` (5): Colour contrast ratios, upload status copy and a source-text check of MainActivity.kt.
- `ui/CraftPickerSourceTest.kt` (7): Substring checks on MainActivity.kt and picker files; the DR/FR source parity check skips whenever the sibling checkout is absent.
- `ui/designworkshop/CoverRowsTest.kt` (2): Report cover row cap and pinned row order; a layout constant, not data
- `ui/designworkshop/CreateWorkshopOutcomeTest.kt` (5): Three-branch classifyCreate run against the test's own isTransient lambda; never touches the real transient rule
- `ui/designworkshop/DesignerProfileRequiredFieldsTest.kt` (13): Reads backend designers.py as text; rest is client-side required/email copy the server already enforces (422, EmailStr)
- `ui/designworkshop/DesignerProfileUnsavedWorkTest.kt` (8): designerProfileHasUnsavedEdits is typed != saved; data-class equality
- `ui/designworkshop/DwAdoptOfferScopeTest.kt` (4): dwOfferDraftMove is !mayCreate && mayRunWorkshops; role gate tested in data/DwWorkshopCreationTest. Listed in test_role_ladder_parity.py
- `ui/designworkshop/DwAiVerbSurfaceGuardTest.kt` (3): Reads verb-surface .kt as text for banned tokens and copy; an AI provenance rule, not a security/privacy guard
- `ui/designworkshop/DwAiVerbWordingTest.kt` (26): AI verb sentences, countdown and tier wording, passage preview; copy and UI selection, no data written
- `ui/designworkshop/DwCascadeClearTest.kt` (9): dwCascadeClearsChild is a three-term && ; the rest is message copy
- `ui/designworkshop/DwDesignerPickerTest.kt` (5): Designer picker stand-down sentences; copy only
- `ui/designworkshop/DwDocumentOpenTargetTest.kt` (10): Open-target choice for a preview, a source-text dead-code check and withheld/downloadable copy
- `ui/designworkshop/DwFieldHelpTest.kt` (6): Long-press timing and help card placement
- `ui/designworkshop/DwFindingsSurfaceTest.kt` (7): Registry field-presence checks for the findings panel and an unsynced-sheet count that only gates a caution line
- `ui/designworkshop/DwMediaCarouselSubjectTest.kt` (11): Carousel arrow singular/plural wording
- `ui/designworkshop/DwModelViewerTest.kt` (4): 3D model format lookup, labels and a constant viewer URL
- `ui/designworkshop/DwPhotoMeasureFieldTest.kt` (23): Source-text panel guards, measurement offer wiring off the registry and summary copy
- `ui/designworkshop/DwRankableListDragTest.kt` (10): Drag gesture geometry (target, travel, auto-scroll band, heading); the stored reorder itself is dwMoveTo, not exercised here
- `ui/designworkshop/DwSketchDerivationPhotoTest.kt` (22): Reads portal .tsx and panel .kt as text; rest is card copy and registry wiring
- `ui/designworkshop/DwSketchRectifyFieldTest.kt` (6): Which registry fields offer the rectify card; registry wiring
- `ui/designworkshop/DwSketchRectifyGuessTest.kt` (8): Auto-guess of sheet corners; the manual path stays, a wrong guess loses nothing
- `ui/designworkshop/DwSketchTentativeTest.kt` (8): Display order of tentative rows in the chooser; stored order untouched
- `ui/designworkshop/DwSketchTraceCropTest.kt` (20): Crop box geometry, buffer copy for the trace input, readout copy and a source-text drag check; no stored record is written
- `ui/designworkshop/DwSketchTraceFailureTest.kt` (8): Trace failure sentences
- `ui/designworkshop/DwSketchTraceParamsTest.kt` (20): UI control table (labels, slider bounds, disclosure) vs trace-engine/spec.json plus .kt/.tsx reads; spec parity is pinned by core PresetsGoldenTest
- `ui/designworkshop/DwSketchTracePlateMathTest.kt` (10): Comparison plate pixel maths and copy, plus a portal .ts text read; a preview aid, no stored data
- `ui/designworkshop/DwSketchTraceSessionTest.kt` (12): DwTraceSession (JS host protocol) is never constructed in src/main; the Kotlin trace runtime replaced it
- `ui/designworkshop/DwSketchTraceStagesTest.kt` (11): Progress stages, inactive-control copy and knob names vs frontend/lib/trace text and spec.json; knob protection is pinned by core SubjectsTest
- `ui/designworkshop/DwSketchTraceWireTest.kt` (16): Envelope/patch tests cover the JS host (DwTraceSession) nothing in production calls; ARGB, ceiling and size helpers are not data-loss guards
- `ui/designworkshop/DwStagePreviewTest.kt` (14): Fit/zoom layout math, a source-text check of DwReportSheets.kt, and preview-only draft merging that is never persisted or exported
- `ui/designworkshop/DwTraceKotlinParamsTest.kt` (22): Reads frontend params.ts as text for key parity; the rest is in-memory panel plumbing (params are never persisted) and clamps core PresetsGoldenTest covers
- `ui/designworkshop/DwTraceKotlinPresetsTest.kt` (18): Styles, subjects, idempotence and identity are already pinned against the web by core-pipeline PresetsGoldenTest and SubjectsTest
- `ui/designworkshop/DwTraceKotlinRuntimeTest.kt` (23): Re-runs the core pipeline (PipelineTest/ConformanceTest cover it), reads geometryToSvg.ts and trace.worker.ts as text, copy and memory sentences
- `ui/designworkshop/DwWorkshopNameFieldTest.kt` (19): Workshop-name picker wording, notices and a UI role predicate; no data, contract or security behaviour
- `ui/designworkshop/ReportRecordingPlaceTest.kt` (5): Wording and placement of the recording-place provenance line in the report
- `ui/designworkshop/ReportSignOffTest.kt` (3): Wording of the approval and hand-on lines printed after the signatures
- `ui/designworkshop/WorkshopOriginsTest.kt` (3): Navigation-origin memory (UI) plus a MainActivity.kt source-text check
- `ui/DistrictShapesTest.kt` (2): Map boundary blob completeness read against a frontend manifest; map shading is not a critical journey.
- `ui/DwCameraRefusalTest.kt` (7): Camera refusal sentence wording.
- `ui/DwCameraStepTest.kt` (3): Camera bind wrapper value/failure/cancel passthrough; framework plumbing.
- `ui/MapZoomTest.kt` (8): Pinch, pan and double-tap zoom maths for the map.
- `ui/MediaActionColorsTest.kt` (3): Media button colour contrast ratios.
- `ui/OpenableCardTest.kt` (6): All six tests are source-text or layout checks; mainSource has no other user now that DwWorkshopPagedListTest dropped its calls.
- `ui/PlaceSearchMessageTest.kt` (8): Place search status sentences.
- `ui/PlacesStateFilterTest.kt` (2): Sorting and filtering map places by state name.
- `ui/PlayerRenderersTest.kt` (2): Reflects into ExoPlayer DefaultRenderersFactory private flags; library configuration.
- `ui/questionnaires/QuestionnaireDictationParityTest.kt` (3): Reads screen .kt files to check which boxes dictate; UI wiring by source text
- `ui/questionnaires/QuestionnaireOfferedTranscriptTest.kt` (7): Filename cases duplicate QuestionnaireTranscriptDocumentTest; the rest reads QuestionnaireTranscriptPanel.kt and MainActivity.kt source
- `ui/questionnaires/QuestionnaireOfflineCopyTest.kt` (4): Asserts offline message wording only
- `ui/questionnaires/QuestionnaireOfflineCreateTest.kt` (4): resolveTempId is covered by data/OfflineDeferralsTest; the other three tests are source text
- `ui/QuickJumpKeyboardTest.kt` (2): Substring checks that keyboard dismissal precedes open in DataBrowserScreen.kt.
- `ui/RegisterListNoticeTest.kt` (5): Empty, offline and failed list notice sentences.
- `ui/RequiredMarkTest.kt` (6): Styling of the required asterisk span.
- `ui/ReviewQueueCopyTest.kt` (4): Review queue cut notice sentences.
- `ui/SearchableSelectEmptyStateTest.kt` (10): Picker empty-state and count sentences plus a threshold constant.
- `ui/SearchMemoryTest.kt` (4): Remembers search filters between visits; UI convenience.
- `ui/TaskPickerCopyTest.kt` (6): Task picker cut notice sentences.
- `ui/TypeScaleGuardTest.kt` (3): Type scale guard over literal font sizes.
- `ui/UserMessageSourceTest.kt` (1): Regex scan banning raw throwable messages on screen; a UI wording rule.
- `ui/WalkthroughDecksTest.kt` (11): Walkthrough deck contents parsed from the web guide source.
- `ui/WalkthroughFacetsTest.kt` (11): Walkthrough step summary and caution wording.
- `ui/WalkthroughStepsTest.kt` (12): Walkthrough step list parsed from web source and wording rules.
- `ui/WalkthroughSurfaceTest.kt` (13): Substring checks on walkthrough wiring in MainActivity.kt and friends.
- `ui/WorkshopAccessQueueCopyTest.kt` (9): Workshop access queue notices and refusal classification for a screen the server gates.

### Trimmed (311)

- `AdminHubEntryTest.kt` (8 to 4, K1): Dropped two copy tests and two tile checks implied by the exact masterOnly set; kept admin hub role gates (master-only, review, master sees all)
- `data/AadhaarVerificationTest.kt` (6 to 2, K1): Kept Aadhaar flags default off and per-switch; dropped cache round trip (framework), QR sniff (trivial), web consent copy (source-text), consent body (trivial)
- `data/AccessRosterWireTest.kt` (6 to 4, K1): Kept explicit-null clear, PATCH cannot move email/status, unknown row decodes PENDING, decision body; dropped trim (trivial) and constants
- `data/AnswerDraftsHandsetTest.kt` (4 to 2, K3): Kept accept sends edit or draft and the wire decode; dropped badge copy and web .tsx copy check (source-text)
- `data/AppNotificationsTest.kt` (13 to 7, K2): Kept offline read-mark queue, replay race, legacy all-mark, server cap, alert dedup, refusal drop; dropped source-text, copy, time formatter, link parse, edge
- `data/AppUpdateIntegrityTest.kt` (8 to 3, K2): Kept truncated APK deleted and refused, whole APK passes, undeclared size passes; dropped internal size helper cases, empty-body variant, message copy
- `data/ChangePasswordSessionTest.kt` (12 to 11, K1): Kept session adoption, refused change, probe paths, gate verdicts; dropped body-decode test (MapSerializer); token-in-body still covered by the no-header test
- `data/CleanPhotoTest.kt` (13 to 4, K2): Kept old outbox decode, copy carries its original to the complete body, media row decode, queue target; dropped engine, labels, ordering, naming
- `data/CoalescedLoaderTest.kt` (4 to 3, K2): Kept each caller gets its own row, key-by-key fallback for old servers, split under the server ceiling; dropped failed-batch edge
- `data/ConnectivityBannersTest.kt` (6 to 1, K2): Kept outbox tray lists only this account's waiting entries with files; dropped banner sentences and status copy
- `data/CoverageMathTest.kt` (5 to 3, K3): Kept breaks/bins and fills against coverage-parity.json (web byte-identical fixture) and the query params; dropped legend copy and marker clustering
- `data/CraftCatalogueSearchIndexTest.kt` (3 to 1, K5): Kept stale-index check after a catalogue refresh; dropped refactor-equivalence tests against a reference copy of the old code
- `data/CraftCatalogueTest.kt` (9 to 5, K2): Kept search happy path, exact-one text match, offline cache, 304 keeps list (has a copy-constant tail), web fixture parity; dropped counts, variants, constants
- `data/CrossPortalPrefillTest.kt` (12 to 7, K1): Kept prefill, consent coverage, typed Pehchan kept, refresh diff, address fix, card lookup body, consentless refusal; dropped source-text, copy
- `data/DerivedFieldTest.kt` (22 to 3, K5): Display-only computed hint (server derives the stored value); kept one case per kind (days, product, sum), dropped 19 parametrised variants
- `data/DesignerPrefillTest.kt` (34 to 3, K2): Kept typed boxes never overwritten, deprecated keys never written, queued save keeps location; dropped field maps, formatters, DesignerPrefillParityTest
- `data/DesignWorkshopInspectionFeedbackTest.kt` (22 to 14, K2): Kept queued-note Send/Hold, Wait vs Refused, idempotent filing, body, merge, review queue, per-account store, damaged file; dropped variants and copy
- `data/DesignWorkshopInspectionsTest.kt` (38 to 8, K1): Kept assignments never silently ended, payload, missing readOnly is read-only, 3 reading cases; dropped error copy, notices, picker edges, trivia
- `data/DesignWorkshopListingTest.kt` (10 to 5, K2): Kept granted workshop on page two, duplicate rows once, capped walk admits prefix, partial pages kept, page-one failure surfaces; dropped edges
- `data/DesignWorkshopViewersTest.kt` (31 to 6, K1): Kept viewer grants never silently revoked (suspended, searched-out, reader's own, creator row) and the add/remove payload; dropped copy, picker edges, trivia
- `data/DwAiLayerReadsTest.kt` (9 to 2, K3): Kept server market-analysis golden read-back and malformed-payload safety; dropped allowance mapping (covered in DwAiVerbAllowanceTest), trivial decodes, copy
- `data/DwAiVerbAllowanceTest.kt` (21 to 5, K3): Kept spent at zero, per-account and per-day isolation, learning from the server answer, throttle vs cap; dropped 16 edge variants and copy
- `data/DwAiVerbGateTest.kt` (18 to 3, K1): Kept consent gate (ready, unread draft holds, refusal stops AI); dropped copy, ordering, bounds; prompt-injection guard is test_ai_verbs.py on the backend
- `data/DwAiVerbWireTest.kt` (24 to 6, K3): Kept live 201 decode, allowance keys, proofread/translate body branches, one cue read; dropped repeat decodes, trivial bodies, path enum, formatters, constants
- `data/DwAsrModelEndpointTest.kt` (8 to 6, K1): Kept route path, path-traversal refusal, manifest digest/size/unpublished verdicts, agreement is not install; dropped URL join and absent-model variant
- `data/DwAsrModelOfferTest.kt` (14 to 4, K2): Kept staged files first, download only when the endpoint publishes, unknown endpoint offers nothing, storage gate; dropped button-state variants and copy
- `data/DwAsrModelTest.kt` (13 to 3, K1): Kept pinned files need real digest/size/bare name, heads open only pinned files, no wrong-language head; dropped constants, copy, plural helper
- `data/DwAsrRuntimeTest.kt` (34 to 3, K1): Kept dwAsrVerify sha256 checks used by every live model download; engine download path is dead (engine ships in APK, DW_ASR_ARTIFACTS empty), rest copy
- `data/DwConditionalRequirementTest.kt` (10 to 3, K3): Kept server-mirrored override-reason rule, its clearing, and the shipped registry asset firing it; dropped variants and a StageScreen.kt source-text check
- `data/DwCopySourcesTest.kt` (5 to 2, K2): Kept copy never overwrites a typed answer and copiedFrom only on a copy; dropped stage constant, pending-copy marks, preview formatter
- `data/DwCustomCompletenessTest.kt` (10 to 4, K5): Kept required custom field counted, retired never blocks, per-stage pairing, submission readiness addresses it; dropped ordering, labels, edges, refactor guard
- `data/DwCustomDefinitionWireTest.kt` (6 to 3, K3): Kept live definition decode, every field attribute, forward-compatible v1.1 payload; dropped repeat decodes of the same payload and the NONE_DEFINED copy
- `data/DwCustomPayloadTest.kt` (13 to 10, K2): Kept the merge/replace/empty-container rules that stop custom answers being wiped, scratch keys and emptiedEntities guards; dropped variants and ordering
- `data/DwCustomSectionsTest.kt` (16 to 3, K2): Kept unread cache is not 'none defined', retired sections retire fields, shared key resolves to the live field; dropped copy, ordering, type maps, mappings
- `data/DwDesignerTeamTest.kt` (27 to 6, K3): Kept removed lead stays out, one/many-designer create bodies, searched-out pick kept, old and new drafts keep the team; dropped field-level twins, copy
- `data/DwDesignRatingsTest.kt` (48 to 7, K2): Kept arrangement never drops unsent rows or blanks an unread stage, local order kept, ledger privacy defaults, rating body; dropped ordering, copy, enums
- `data/DwDetachDeletesOneFileTest.kt` (5 to 3, K2): Kept detach deletes the removed file, never a blank path, never bytes a survivor names; dropped two null-in null-out variants
- `data/DwDeviceSyncBannerTest.kt` (7 to 1, K2): Kept refused answers are not shown as waiting for signal (they never upload by themselves); dropped headline and plural copy variants
- `data/DwDeviceTierTest.kt` (54 to 3, K2): Kept Tier 2 never runs during capture, a crashed model is not re-offered, no download fills storage; dropped catalogue constants, bands, dead path, copy
- `data/DwDictationAllowanceTest.kt` (16 to 5, K3): Kept IST day boundary the server keys by, per-account and per-day isolation, spent at zero, learning from the server answer; dropped variants, timing
- `data/DwDictationConsentTest.kt` (12 to 6, K1): Kept strict consent tokens and merge rules (withdrawal wins, newer local pushed, unorderable is refusal, offline kept, synced yields); dropped copy
- `data/DwDictationLadderTest.kt` (46 to 5, K1): Kept the all-combinations invariant (no server rung on refusal, spent cap, offline, local-only workshop), local-first order, offline pack; dropped copy
- `data/DwDownloadTest.kt` (26 to 2, K2): Meter speed/ETA/label copy and helpers went; kept resume-plan and 206-range guards that stop a wrong-prefix stitch (also used by DwImageModels resume)
- `data/DwDraftOwnershipTest.kt` (6 to 3, K1): Row copy and a no-session edge went; kept other-account/own/legacy truth table (overlaps sibling OutboxOwnerAccountTest, WorkshopDraftOwnerStampTest)
- `data/DwDroppedAnswerTest.kt` (20 to 9, K2): Banner/summary wording, hasFailures and trivial record checks went; kept not-backed-up status and withheld-custom-key body/persistence rules
- `data/DwEmptiedStageStillPushesTest.kt` (9 to 6, K2): Three silence variants (unread, unknown entity, local-only) went; kept deletion/answers/acknowledged push rules and the deletion payload
- `data/DwEmptiedStageSurvivesTheOpenTest.kt` (8 to 5, K2): Offline, already-read (repeat of test 1) and blank-seed plan variants went; kept emptied/row-deletion/seed/typed plans and the end-to-end fold
- `data/DwFieldProvenanceWireTest.kt` (12 to 7, K3): Attribution label wording, timezone and padding tests went; kept provenance decode, legacy/unknown-source decode and no-stamp-sent body
- `data/DwFoldHonoursDeletedRowTest.kt` (7 to 5, K2): Fold notice copy and the no-deletion baseline went; kept deleted row not resurrected, deletion record kept, payload sweep, client key, new rows
- `data/DwGalleryFloorTest.kt` (12 to 3, K5): Scorer internals, constants and a bundled-asset value check went; kept validator ignores floor and submit readiness blocks short / passes full gallery
- `data/DwHeldDraftsTest.kt` (8 to 4, K2): Ask truth table, signed-out edge, already-gone and confirm copy went; kept per-account keep, discard of others only, discard to trash
- `data/DwIdentityLocalReadTest.kt` (11 to 4, K1): Source labels, confidence, dedupe, kind routing and refusal wording went; kept checksum refusal, normalisation parity, unlabelled drop, no number in text
- `data/DwIdentityOcrWireTest.kt` (9 to 4, K1): Old-shape, rejected-count, ordering, dedupe and checksum repeat went; kept payload decode, requiresConfirmation default, kind split, short pehchan
- `data/DwIdentityRetentionTest.kt` (12 to 7, K1): Outcome/blurb/suffix wording tests went; kept discard-by-default parsing, stored-false semantics and retention reply decode
- `data/DwImageModelsTest.kt` (10 to 4, K1): Catalogue constants, tier/ABI gating, sha256 framework and wrapper resume test went; kept path traversal refusal, listing decode, pin check, verified promote
- `data/DwInterruptedCreateTest.kt` (18 to 9, K2): Edge variants, two claim variants and copy went; kept found, ambiguous, other account, claimed, exact title, time window, minted-row claim, decline rule
- `data/DwLocalWorkshopsTest.kt` (25 to 6, K1): DTO round trips, date/status filters, UI states and design repeats went; kept per-account isolation, revocation, offline fallback, cancel, signed-out
- `data/DwMeasurementMarkersTest.kt` (14 to 8, K3): Edit variants, constant set and no-key repeat went; kept marker body, drop on edit, vision echo, legacy server, technique/column guards, outbox replay
- `data/DwOfflineWorkshopKindTest.kt` (7 to 1, K2): Framework round trips and UI list filter tests went; kept the older-draft decode with no workshopKind
- `data/DwPhotoGateTest.kt` (26 to 3, K5): Wording, duplicate/resolution variants, gallery progress copy and flag-row helpers went; kept sharp admitted, blurred refused, flat subject admitted
- `data/DwPhotoIntakeTest.kt` (38 to 3, K2): Stage-proposal ranking, EXIF/timezone parsing and evidence wording variants went; kept nothing dropped, registry-to-proposal path, appendMediaRef
- `data/DwPhotoMeasureTest.kt` (42 to 4, K2): Solver internals, uncertainty maths, rounding and refusal variants went; kept scale and tilt measurements, NaN/Infinity refusal, unit conversion
- `data/DwPlanFollowupsTest.kt` (7 to 3, K2): Roster report copy and a source-text wiring test went; kept dwCopiesAfterPush settle, newer-mark race and server stamp kept (only coverage)
- `data/DwProvenanceIsNotWorkTest.kt` (8 to 4, K2): Stranded-stage UI and three repeats of DwEmptiedStageStillPushesTest went; kept provenance-only silence, wire strip, real answer, read plan
- `data/DwProvenanceReportTest.kt` (16 to 3, K3): Tally/headline, value formatting, title, wording and a source-text scan went; kept real payload decode, empty map decode and deleted-record decode
- `data/DwQrEncodeTest.kt` (11 to 3, K3): Mask/penalty/version parity, tables, alphanumeric and SVG string parity went; kept module-by-module oracle golden, never-truncate refusals, SVG covers matrix
- `data/DwQrLiveFrameTest.kt` (21 to 2, K5): Reticle/crop/rotation geometry, plane stride, buffer and variant round trips went; kept live print-scan-parse via production decoder and in-reticle sighting
- `data/DwReferenceFallbackOwnerTest.kt` (5 to 3, K1): Kept poisoned-cache, cross-workshop leak and offline-merge checks; ALL-scope variant and cache-sharing convenience went
- `data/DwReferencePagingTest.kt` (8 to 4, K2): Kept whole-list paging, offset-ignoring loop guard, partial on failure, list-route paging; perf, cap and heuristic variants went
- `data/DwReferenceScopeWireTest.kt` (7 to 2, K3): Kept no-empty-scope (422) and scope+filterBy query contract; subset URL cases and cache-key trivia (covered by FallbackOwner) went
- `data/DwReferenceWireTest.kt` (14 to 6, K3): Kept live-payload decode (options, sublabel, data, flags, tentative) and old-cache decode; hint copy, trivial cache shape and fixture checks went
- `data/DwReportApprovalTest.kt` (12 to 3, K2): Kept sign-off key decode, frozen-report gate and freeze memo reset; sign-off sentences, role labels and default-null decodes went
- `data/DwReportHistoryTest.kt` (35 to 4, K2): Kept export-diff core (touched/identical, add/rewrite/remove, capped timeline withdraws identical claim, mixed); 31 copy, label and edge variants went
- `data/DwRetryKeepsServerNotesTest.kt` (4 to 2, K2): Kept dropped-key and per-field refusal surviving Try again (shipped regression); sticky-note clearing and no-op cases went
- `data/DwSchemaSkewRetryTest.kt` (13 to 3, K2): -protected; kept same-run block, stage skew-vs-rejection test (covers both parse arms and next-run retry), old-draft decode; variants and copy went
- `data/DwSketchRectifyTest.kt` (24 to 6, K5): Kept corner order, collinear refusal, end-to-end straightening, long-edge clamp, threshold quality, makePlate output; internal helper and variant checks went
- `data/DwStageCaptureTest.kt` (13 to 6, K2): Kept auto-number no-collision, existing numbers untouched, computed patch, typed legacy value kept, FILL blank-only, assist decode; helpers and asset text went
- `data/DwStageRefusalSurvivesTheStageTest.kt` (11 to 5, K2): Kept on-disk round trip and old-draft decode, wire equals disk, empty record clears, dropped-key card, carry by row key; helpers and heading copy went
- `data/DwStageRefusalTest.kt` (22 to 8, K3): Kept 422 error-map decode (sent rows, custom, unknown key, unplaced), holdings read, new-refusal carry, row-level conflict; copy and duplicates went
- `data/DwStageWriteBackTest.kt` (10 to 5, K2): Kept undeclared rows survive, deleted row goes, deletion-record adoption, in-flight deletion kept, cancel-safe refresh; null and order trivia went
- `data/DwStorageRefusalTriageTest.kt` (5 to 3, K2): Kept not-an-IOException, transient statuses retried and settled statuses not; trivial getter checks went
- `data/DwStrandedStageTest.kt` (4 to 2, K2): Kept stranded-stage detection for values, rows and custom answers; negative no-op cases went
- `data/DwSubmissionReadinessTest.kt` (16 to 3, K5): Kept required-blocks gate, report pre-checks, blocking list equals scorer; links, focus, copy went (deprecated also in DwCustomCompletenessTest)
- `data/DwTextFormatParityTest.kt` (7 to 5, K1): Kept shared vector parity, Aadhaar refused before masking, mask re-coercion, unknown format; mask variant (in vectors) and message precedence went
- `data/DwTier2InstallTest.kt` (14 to 2, K2): Kept never-retry-failed-model and never-run-beside-capture gates; offer states, labels, prompts, copy, source text went (body in DwTier2LayerTest)
- `data/DwTier2LayerTest.kt` (12 to 3, K3): Kept layer body values, source-key shape and exact AiOnDeviceLayerIn key set; source-text, gradle-text, constants and require() checks went
- `data/DwTier2ModelsTest.kt` (12 to 4, K1): Kept download gate, size+digest verification, artifact path/digest guards, pinned https URL; catalogue constants, fit variants and copy went
- `data/DwUnsentDeletionTest.kt` (11 to 1, K2): Kept unsent deletion means not fully synced; summary and banner wording went
- `data/DwWorkshopCardsTest.kt` (20 to 3, K1): Kept artisan card prints no PII, print-scan-find round trip, anti-PII gate on cards; helpers, layout, copy and DwWorkshopCodesTest duplicates went
- `data/DwWorkshopCodesTest.kt` (23 to 8, K1): Kept typed-code tolerance, corruption refusal, PII refusal, web check golden, letter parity, no existence leak, row id match; copy, variants went
- `data/DwWorkshopCreationTest.kt` (19 to 13, K1): Kept create-role gate, mint and decline gates, offline start classification, adoption data-safety tests; copy, duplicate and edge cases went
- `data/DwWorkshopSearchRegistryTest.kt` (4 to 1, K5): Kept every entity of the shipped registry is searchable; registry-content and hard-coded web table checks went
- `data/DwWorkshopSearchTest.kt` (36 to 5, K5): Kept Odia happy path, nukta spelling match, REF by label, rich text as prose, empty draft safe; 31 tokeniser, snippet and ranking variants went
- `data/ExportScaleTest.kt` (4 to 3, K2): Kept mm-per-pixel scale, resize/crop composition and rectification ending the scale; size-label formatting went
- `data/FormDraftStoreTest.kt` (13 to 9, K2): Kept round trip, per-account isolation, clear scope, damaged and newer files kept, path escape, held-back answers, sweep; trivia went
- `data/IdentityCardTextTest.kt` (20 to 4, K1): Kept grouped read, VID never read as Aadhaar, Indic digits no crash, offers pass validator; variants went (checksum in DwIdentityLocalReadTest)
- `data/ImageQualityParityTest.kt` (14 to 3, K3): Kept web parity over the measurement corpus and the blur verdict both ways; constants, internal steps, bands and finding copy went
- `data/InlineMediaWireTest.kt` (8 to 5, K2): Kept inline photo sent under server id, prose intact, stage held while local, server ids pass, media field behaviour; helper identity checks went
- `data/InspectionNotesSyncTest.kt` (12 to 10, K2): Kept inspection-note outbox: body, routes, offline wait, held not lost, idempotent replay, ended-assignment purge, offline read; 5xx, queue cache went
- `data/InterviewArtisanScopeWireTest.kt` (8 to 3, K3): Kept workshopIds vs designWorkshopId query contract and never-both rule; variants and cache-key checks went
- `data/InterviewCorrectionTest.kt` (13 to 6, K2): Kept queued body (no null clears, changes + version, explicit clear), conflict review, note guard, no bare queue; labels, copy, review filters went
- `data/InterviewOwnedAnswersTest.kt` (5 to 3, K1): Kept owned-answer refusal decode, send-without keeps other answers, only changed answers sent; variants and tray label/source-text went
- `data/JsNumberParityTest.kt` (2 to 1, K3): Kept the JS number spelling parity table; the coordinate sweep is an exhaustive variant of it
- `data/LocalNetworkHostTest.kt` (8 to 1, K1): Kept production and public hosts never trigger the local-network permission; dev-host range variants went
- `data/ManifestStreamTest.kt` (11 to 5, K2): Kept NDJSON detection, streaming decode, damaged line loses one file, content/url and folder fields decode; header parsing and variants went
- `data/MeasurementGridMarkerTest.kt` (6 to 3, K2): Kept grid purpose survives the offline outbox, legacy outbox entry decodes, outbox round trip; constants and absent-key variant went
- `data/MediaCdnHostTest.kt` (2 to 1, K2): Kept signed CloudFront URL passes through ExplorerPaths.resolve (only guard left); network_security_config.xml source-text check went
- `data/MediaDownloadsTest.kt` (11 to 2, K1): Kept filesystem-safe download names and the outbox tray listing queued files; mime maps and name formatting went
- `data/MediaUrlRefreshTest.kt` (25 to 5, K2): Kept S3 and CloudFront expiry, offline costs no attempt, one reload per failure, second failure costs nothing (loop guard); parse and verdict variants went
- `data/MoneyRoundingParityTest.kt` (5 to 3, K3): Kept server rounding cases, nearest-even vs round-down, ordinary amounts with rupee and commas; negative and formula variants went
- `data/NonFiniteValueTest.kt` (7 to 3, K2): Kept NaN, infinity, stored non-finite refusal; ordinary amounts left to MoneyRoundingParityTest 'ordinary amounts are stored exactly as before'
- `data/NotificationPreferencesTest.kt` (5 to 2, K3): Kept response decode and partial-update body; dropped enum map, copy and web source-text label checks plus repoFile helper
- `data/OfflineDeferralsTest.kt` (18 to 15, K2): Kept idempotency, stale-correction, temp-id, legacy-decode and rebase outbox tests; dropped tray copy, framework round trip and sync throttle
- `data/OfflineEverywhereTest.kt` (9 to 4, K2): Kept background retry gate, queued upload metadata, no-link upload and measurement draft restore; dropped copy, framework round trips, duplicate decode
- `data/OfflineExportRecordTest.kt` (6 to 2, K2): Kept queued export record survives outbox and truncated flag decode; dropped framework decode failure, constant and data-class default checks
- `data/OfflineQueueMessageTest.kt` (6 to 1, K2): Kept the warning that names unreadable captures (silent media loss); dropped wording and length checks
- `data/OidcSignInTest.kt` (9 to 4, K1): Kept https redirect gate, nonce digest, random state and login body; dropped config constants, tenant UX, copy and manifest source-text
- `data/OutboxBannerTest.kt` (19 to 1, K1): Kept tray lists refusals and never shows the payload; dropped banner/tray/retry wording, plurals, icon and label checks
- `data/OutboxClientKeyTest.kt` (14 to 4, K2): Kept key minting on guarded creates, none on corrections, key persisted, key on wire; dropped map variants, framework, retrofit and copy checks
- `data/OutboxConflictTest.kt` (20 to 4, K2): Kept 409 clash classifier both ways, clash parks not skew, conflict flag and media persist; dropped sentence/dialog copy, data-class copy and legacy decode
- `data/OutboxDanglingReferenceTest.kt` (24 to 5, K2): Kept missing-reference classifier, field naming, candidates, 422 value guard, queue round trip; dropped backend .py source-text, copy, UI rows, legacy decode
- `data/OutboxOwnerAccountTest.kt` (11 to 4, K1): Kept send gate for another account's entries, ownerless drains, owner stamp persists, bulk retry skips theirs; dropped banner counts and row flags
- `data/OutboxPossibleDuplicateTest.kt` (8 to 4, K2): Kept 409 hold parse, same-person attach, different-person resend with acks, merged survivor redirect; dropped tray copy, sheet UI, cap and default checks
- `data/OutboxSchemaSkewRetryTest.kt` (9 to 4, K2): Kept the outbox's own retry rules: a schema-skew refusal is re-attempted next run, a files refusal keeps binding, an old entry decodes as person-only, and the stamp survives the queue file
- `data/OutboxUnfiledSentinelTest.kt` (7 to 3, K2): Kept filled box never unfiled, only chosen absence clears on replay, one picker cannot unfile the other column; dropped variants and constants
- `data/OwnerFilterWireTest.kt` (5 to 3, K3): Kept createdBy, completeness and uploadedBy query parameter contract; dropped Retrofit null-omission and parameter coexistence checks
- `data/PasswordChangeRequiredTest.kt` (18 to 9, K1): Kept header predicate, session verdicts, session-ended rule and outbox handling of the gate; dropped exception variants, body re-read and signal counters
- `data/PasswordLinkCheckTest.kt` (8 to 3, K1): Kept token-in-POST-never-URL, no GET fallback on other refusals, log redaction of token and session; dropped old-server fallback, retry and decode variants
- `data/PendingCardsTest.kt` (9 to 5, K2): Kept pending card find, substitute, unmatched hold, offline wait and queued body substitution; dropped variant outcomes and waiting-to-sync UI checks
- `data/PlaceSearchBiasTest.kt` (6 to 1, K3): Kept the non-finite centre leaves no proximity in the URL; dropped range, swap and identity variants
- `data/PlaceSearchParityTest.kt` (8 to 2, K3): Kept URL and parsed-hit parity against the web fixture; dropped constant, failure copy, camera, Leaflet script and blank-key checks
- `data/QuestionnaireBundleTest.kt` (19 to 8, K1): Kept live-question export, no respondent data, round trip, truncated, newer version, bomb, filename traversal, digest verdict; dropped copy and variants
- `data/QuestionnaireFormsLibraryTest.kt` (14 to 6, K2): Kept upload, keyed authoring online/offline, handoff, soft delete, per-account cache; dropped download names, labels, tabs and feature-marker-only cases
- `data/QuestionnaireIdempotencyKeysTest.kt` (2 to 1, K2): Kept stable server-valid adoption keys; dropped the source-text check of Retrofit and repository wiring
- `data/QuestionnaireInterchangeTest.kt` (21 to 5, K3): Kept three report decodes, problem filter keeping real errors, download name traversal; dropped tally, notice copy, enum map and filename variants
- `data/QuestionnaireListingTest.kt` (11 to 3, K2): Kept all rows reached, capped walk admits prefix, partial failure keeps page one; dropped failing-first proof, variants and walk parity duplicate
- `data/QuestionnaireMergeRefusalTest.kt` (12 to 2, K3): Kept merge conflict decode and 409 duplicate-set holder decode; dropped message fallbacks, blank variants and body re-read
- `data/QuestionnaireReuseOutboxTest.kt` (7 to 5, K2): Kept reuse ordering and temp-id gates, offline queue with key, drain with key and server ids, unsaved workshop wait; dropped trivial online gates
- `data/ReadCacheTest.kt` (8 to 4, K1): Kept live read kept, offline serves copy, refusals never served from cache, other account never sees copy; dropped predicate variants and notice copy
- `data/RecordCompletenessTest.kt` (9 to 3, K3): Kept shared vectors, bundled asset equals shared file, API block decode; dropped sentence copy, rule picking, cache file, chip UI and count helpers
- `data/RecordEditAccessTest.kt` (6 to 2, K1): Kept fill-empty field locks and editAccess decode; dropped refusal copy, trivial no-refusal case and status map
- `data/RecordEditDiffTest.kt` (10 to 7, K2): Kept edit diffing: unchanged sends nothing, formatting not a change, real change, clear as null, set compare, fallback, measurement methods
- `data/RecordPatchEncodingTest.kt` (7 to 1, K3): Kept every enum and flag at its default stays on the PATCH wire; dropped per-type variants covered by it and framework omission checks
- `data/RefusalSentenceTest.kt` (12 to 2, K3): Protected (release-0.0.4-targeted). Kept old and new 422 validation shape parsing with namedFields; dropped status sentences, nginx page and fallback copy
- `data/ReportStoresAccountScopeTest.kt` (3 to 2, K1): Kept the per-account cache predicate and the source check that both report stores apply it (sole guard of that privacy rule); dropped a round trip
- `data/RequestGateTest.kt` (5 to 3, K2): Kept write-invalidates-read, no-cache recheck and offline backoff that resumes on reconnect; dropped polling budget and backoff-retry detail
- `data/ScanDispatchTest.kt` (5 to 4, K3): Kept both columns of the shared scan-dispatch vectors, fixture byte parity with web, and a failing lookup reading as offline; dropped a constant
- `data/SessionEndedSignalTest.kt` (8 to 4, K1): Kept plain 401 ends session, gated 401 asks for password, only API-host 401s count, credential writes one-shot; dropped variants and an OkHttp resend probe
- `data/StageAuthorityEarnedByReadingTest.kt` (18 to 12, K2): Kept merge-until-read, fold keeps typed values, no duplicate rows, deletions survive and are not resurrected; dropped notice copy and variants
- `data/StagedJournalDamageTest.kt` (10 to 5, K2): Kept salvage of a truncated journal, write-back, set-aside, healthy round trip, atomic write; dropped duplicate owner check and empty-file variants
- `data/StagedJournalRescueFailureTest.kt` (6 to 4, K2): Kept unrescued journal left intact, salvage returned, write refused over the only copy, retry lifts refusal; dropped two variants
- `data/StagedObjectsTest.kt` (4 to 3, K2): Kept delete-once, kept upload handed back, discarded clip never returned; dropped a source-text scan of MainActivity onDispose blocks
- `data/StagePayloadAuthorityTest.kt` (10 to 1, K2): Kept the stale entity key cannot become a deletion; the other nine repeat StageAuthorityEarnedByReading, StageRowMerge and StageSweep cases
- `data/StageRowMergeAuthorityTest.kt` (5 to 3, K2): Kept unread row merges with its client key, one claim per payload, new row gets no invented entry id; dropped two duplicate cases
- `data/StageSweepReachesTheWireTest.kt` (5 to 3, K3): Kept replaceCollections false present on the wire, merge absent when false, emptied entities only under a claim; dropped two duplicates
- `data/StandardValuesParityTest.kt` (5 to 3, K3): Kept the server values file and both shared vector sets; dropped dropdown labels and a phone editing formatter
- `data/ToolArtisansHeadFirstTest.kt` (4 to 1, K2): Kept the head artisan outside the links stays first in names and ids; dropped label wording (ToolScopeParity vectors cover) and chip order
- `data/ToolLinkWireTest.kt` (9 to 3, K3): Kept null lists never reach the server, empty lists survive the outbox, embedded link records decode; dropped legacy, order and constant checks
- `data/ToolSaveBodyTest.kt` (10 to 3, K6): Protected (release-0.0.4-targeted). Kept the 0.0.2 blank craft name regression, blank optionals omitted, product variant; dropped helper variants
- `data/ToolScopeParityTest.kt` (3 to 1, K3): Kept the shared tool-scope vectors; dropped a row label check and a source-text check of MainActivity
- `data/TranscriptInsightEditingTest.kt` (7 to 2, K3): Kept the insight patch body with version and the explicit discardEdits flag (H1 marker stays); dropped limits, labels and permission UI
- `data/TranscriptInsightsDtoTest.kt` (4 to 1, K3): Kept the full insight response decode; dropped default fallbacks, card visibility states and hide-on-404 UI
- `data/TranscriptRefineWireTest.kt` (3 to 2, K3): Kept refine request and response bodies (R1 marker stays); dropped a route reflection check that RequestContractFixturesTest covers
- `data/UnifiedSearchParsingTest.kt` (4 to 2, K5): Kept the unified search response decode and the routing of local and remote results; dropped a routing variant and remote card formatting
- `data/UploadTranscribeOutboxTest.kt` (5 to 1, K2): Kept a queued file sends exactly the transcribe choice it was queued with; dropped legacy rule, round trip and two source-text checks
- `data/WeeklyDigestPreferenceTest.kt` (5 to 2, K3): Kept the preference response decode and the one-field request body; dropped visibility, link recognition and a coverage variant
- `data/WorkshopDraftDowngradeRefusalTest.kt` (5 to 1, K2): Kept a save that cannot set a newer draft aside is refused and leaves its bytes; dropped copy and two duplicates of WorkshopDraftDowngradeTest
- `data/WorkshopDraftDowngradeTest.kt` (6 to 4, K2): Kept newer draft readable, newer bytes set aside on save, ordinary save untouched, older draft migrated; dropped alert copy and a variant
- `explorer/ExplorerAudioRestartTest.kt` (4 to 1, K6): Shipped fix (audio service revived after process death, 0.0.15): kept the stop-on-empty-restart check; dropped the constant, variants and source-text check
- `explorer/ExplorerEngineTest.kt` (17 to 11, K2): Kept zip completeness, byte resume, conversion fallbacks, disk-space refusal, cancel cleanup and report saves; dropped variants, a heap probe and trivia
- `explorer/ExplorerFiltersTest.kt` (16 to 4, K3): Kept query parameter names, the data-explorer contract check, saved-view/web-link parity and the filtered manifest URL; dropped chips, labels and UI state
- `explorer/ExplorerLinksTest.kt` (6 to 1, K1): Kept the rejection of foreign hosts, plain http and other pages; dropped link field parsing
- `explorer/ExplorerOverviewReviewTest.kt` (3 to 1, K3): Kept the backend overview response decode; dropped review wording and the legacy count shape
- `explorer/ExplorerPartsTest.kt` (13 to 5, K1): Kept sign-out wipe, per-user cache, filename traversal strip, unique zip names and report decode; dropped formatting and helpers the engine covers
- `explorer/ExplorerResumeTest.kt` (9 to 5, K2): Kept pause/resume, stale-file refetch, zip validity, zip64 and torn checkpoint; dropped the duplicate bundle resume and the per-job file log
- `explorer/ExplorerRowMetaTest.kt` (6 to 1, K3): Kept the tree entry decode with nullable counts; dropped row wording
- `explorer/ExplorerSortTest.kt` (13 to 1, K3): Kept the tree and transcript-list response decode; dropped sort parsing, labels, memory keys and reload cosmetics
- `explorer/ExplorerStateTest.kt` (25 to 1, K5): Kept folder paging to the last page (browse journey); dropped navigation, back stack, cache display, selection and locate UI state
- `explorer/ExplorerTablesStateTest.kt` (11 to 1, K5): Kept table paging to the last row; dropped debounce, memory, retry and sheet-picking UI state
- `questionnaire/data/AppVersionCodeTest.kt` (2 to 1, K3): Kept the versionCode header the server gates on; dropped the update banner comparison
- `questionnaire/data/ClientClockTest.kt` (2 to 1, K2): Kept the server clock offset and capture-time source sent with every take; dropped the sub-second and bad-header edge cases
- `questionnaire/data/ConsentQueueOwnerTest.kt` (3 to 2, K1): Kept the cross-account hold and its sole wiring check in flushConsents; dropped the reflection check on a field name
- `questionnaire/data/ConsentQueueRulesTest.kt` (3 to 2, K2): Kept which failures keep a queued consent and which drop it; dropped the join-code message rule
- `questionnaire/data/CoverageCacheTest.kt` (7 to 2, K3): Kept offline coverage equal to the server response and delta sync surviving restart; dropped repeat-prompt rule variants
- `questionnaire/data/GuestRespondentTest.kt` (4 to 3, K2): Kept offline guest sessions landing with server ids, step order and the wait for an unlanded form; dropped the id helper test
- `questionnaire/data/OutboxFixTrayTest.kt` (6 to 4, K2): Kept refused take resend/discard, keep-mine conflict, v2-off 404 wait, refused step not re-sent until Send again; dropped two overlapping tray variants
- `questionnaire/data/OutboxKeepsOpenSessionTest.kt` (5 to 3, K2): Kept open-session queueing to Finish, missing-unit recovery and one bad unit not stopping the pass; dropped cleanup and progress
- `questionnaire/data/OutboxOrderTest.kt` (10 to 7, K2): Kept ordered replay, failure isolation, multipart resume, finish last, account isolation, both Record-by conflict paths; dropped tuning and overlaps
- `questionnaire/data/OutboxReportTest.kt` (4 to 1, K3): Kept the end-to-end outbox headers on every request; dropped the counting and header-map unit tests it covers
- `questionnaire/data/QrJoinTest.kt` (4 to 2, K3): Kept the join payload shape and two phones resolving to one session; dropped the ZXing round trip and code normalising
- `questionnaire/data/QuestionnairePagesTest.kt` (3 to 1, K5): Kept walking every page to the last session; dropped loop guard and short-page variants
- `questionnaire/data/RecordByRaceTest.kt` (5 to 2, K2): Kept the two in-flight races that lost a change or a guest; dropped conflict variants covered by OutboxOrderTest
- `questionnaire/data/RecordingFiltersTest.kt` (11 to 2, K3): Kept the shared-vector canonical query and per-account offline rows; dropped chip wording, chip taps and list UI
- `questionnaire/data/SyncPassResilienceTest.kt` (4 to 2, K2): Kept the stuck legacy entry no longer blocking v2 and P13 never discarding a queued take; dropped queue turn order and audio focus mapping
- `questionnaire/data/TypedAnswersTest.kt` (4 to 2, K2): Kept offline saves not clashing with each other and baseVersion on every save; dropped answer display and the P8 prompt rule
- `questionnaire/data/UploadUrlExpiryTest.kt` (4 to 3, K2): Kept expired-signature re-sign, closed-intent skip and multipart restart; dropped the signing-order detail
- `questionnaire/portal/QuestionnaireOutboxAadhaarTest.kt` (3 to 1, K1): Kept AES-sealed queued body holding no Aadhaar; reopen is in QuestionnairePortalTest, backup rule in stricter kept OutboxAadhaarAtRestTest
- `questionnaire/portal/QuestionnairePortalTest.kt` (3 to 2, K1): Dropped a constants check; kept artisan create body (Aadhaar sealed then opened, server shape) and the answer text/document split
- `questionnaire/portal/SessionReadersTest.kt` (2 to 1, K3): Kept the only decode of the interview detail's completeness block; dropped a source-text test (deleted with its @QFeature line)
- `questionnaire/QuestionnaireStringKeysTest.kt` (4 to 1, K6): Kept a release build showing words for a missing key instead of crashing; dropped source scans for string keys and copy
- `questionnaire/ui/AnswerRulesTest.kt` (12 to 4, K2): Kept server-locked answer held in tray, drop-conflicts keeping landed items, richText wire shape, prefill never over typed; dropped UI and pass-throughs
- `questionnaire/ui/CoverageMarksTest.kt` (5 to 1, K3): Kept the server coverage grid decode; dropped glyphs and mark wording
- `questionnaire/ui/InboxActionsTest.kt` (7 to 3, K3): Kept the decide and file-media request bodies and the two inbox routes; dropped row-building UI rules
- `questionnaire/ui/ReadViewRulesTest.kt` (5 to 1, K5): Kept approve held back until the session can be approved (admin approve failure path); dropped history, event and status wording
- `questionnaire/ui/SessionStaleRetryTest.kt` (7 to 3, K2): Kept stale-save merge without overwriting the server, same-field conflict sends nothing, other errors surface; dropped variants
- `questionnaire/ui/SessionV2FeaturesTest.kt` (8 to 4, K2): Kept edit patch, editing a queued create, CSV name traversal strip and CSV route; dropped menu, counts and a duplicate of ApiClientEncodingTest
- `questionnaire/ui/StartSheetRulesTest.kt` (10 to 2, K3): Kept safe config defaults when the server is silent and the per-portal workshop field in the create body; dropped start sheet UI rules
- `questionnaire/ui/UploadFeedbackModelsTest.kt` (10 to 1, K1): Kept who may change a take's sections (server flag, uploader, admin); dropped upload feedback UI and the older-server role variant
- `recording/MicLockTest.kt` (3 to 1, K5): Kept one recorder holding the microphone; dropped failure-cause wording
- `recording/RecordingRulesTest.kt` (5 to 4, K2): Kept take target/roster, PRESENT-not-removed, phone hash equals server hash, admin-only replace; recovery duplicate of RecoveryScannerTest
- `recording/RecoveryScannerTest.kt` (2 to 1, K2): Kept cut-short takes offered back, running/queued never offered; dropped the minutes estimate
- `RecordRegisterCacheTest.kt` (9 to 3, K2): Dropped plain mapping round trips; kept null craftId (no empty foreign key), blank-id refusal and register cache-key isolation
- `report/ChartLabelSizeTest.kt` (6 to 2, K5): Dropped glyph size tests; kept every chart kind and the empty chart rendering, the only cover of the raster path PDF export uses
- `report/DocxContentTest.kt` (4 to 3, K5): Dropped floor-ratio duplicate; kept populated docx (shipped empty-report bug), sections/photos/charts present, empty draft still a valid package
- `report/ReportTemplatePinTest.kt` (15 to 8, K3): Kept server-pinned templates, settings cases, lookup, meta, submission, date; dropped accent/font/palette vectors, choice copy, a pin-case dup, meta
- `report/ReportTranscriptParityTest.kt` (6 to 3, K3): Kept shared-vector annexure parity, warnings parity and the truncation notice; dropped fixture meta, empty case and durations covered by vectors
- `ScreenRestoreTest.kt` (4 to 2, K2): Kept every screen restoring after process death and the bad-token fallback; dropped cases already inside restorableScreenSamples
- `SearchRecordRoutingTest.kt` (10 to 3, K1): Kept search-to-workshop role set, route/row/card agreement and professor split; dropped refusal copy and MainActivity source-text tests
- `transcript/SharedTranscriptTreeTest.kt` (3 to 2, K3): Kept the shared-tree manifest and the DR/FR parity check (sole guards; transcript_android.py --check is not in CI); dropped the copy table equality
- `transcript/SpokenLanguagesTest.kt` (7 to 4, K3): Protected class. Kept web list parity, upload metadata, view/retranscribe wire and the outbox round trip; dropped ordering, search and suggestion UI
- `transcript/TranscribeOnlyTest.kt` (3 to 1, K3): Kept the transcribe-only switch decode and request body; dropped the view decode variant and wording
- `transcript/TranscriptContractTest.kt` (23 to 9, K3): Companion json/repoRoot/example used by 9 transcript tests stays. Kept contract decodes and fixture outputs; dropped wording and format variants
- `transcript/TranscriptDataTest.kt` (4 to 2, K3): Kept the contract's filter query names and the withheld/full data recording decode; dropped the preview decode and chip wording
- `transcript/TranscriptLogicTest.kt` (11 to 2, K1): Kept HTML never interpreted in markdown and the traversal-safe download name; dropped karaoke class, markdown styling and batching
- `transcript/TranscriptNamesTest.kt` (2 to 1, K7): Kept transcript file names against shared/naming-golden.json (NamingTest does not cover TranscriptNames); dropped a variant
- `transcript/TranscriptPreviewTest.kt` (8 to 1, K3): Kept the contract's preview vectors; dropped colours, contrast, palette and reading-mode UI
- `transcript/TranscriptStoreTest.kt` (6 to 4, K2): Kept offline copy per account, 404 never showing the cache, offline edits landing in order, refused edit kept; also holds FakeTranscriptServer
- `transcript/UploadTranscribeChoiceTest.kt` (7 to 2, K1): Kept files unticked for outside transcription by default and the backfill shipping off; dropped UI rules and three source scans
- `ui/AccessRefusalCopyTest.kt` (10 to 3, K3): Panel copy and colour tests went; kept the X-Access-Status header to refusal mapping, the 401 wrong-password case and the no-signal case.
- `ui/AccessRosterNavTest.kt` (6 to 3, K1): Badge and label tests went; kept the access-roster gate (admins only), the nav entry gate and the admin-view-only visibility.
- `ui/AccountRecoveryCopyTest.kt` (17 to 4, K3): Copy, validation and offer-logic tests went; kept server hasPassword precedence and the access and first-password request bodies.
- `ui/AddPersonCopyTest.kt` (7 to 4, K1): Default role, form validation and done-line copy went; kept creatableRoles rank gating (3 tests) and the add-person request body.
- `ui/AddressReferenceBaselineTest.kt` (8 to 2, K2): Cache-vs-baseline choice variants and notice copy went; kept the shipped district asset check and the fresh-install offline artisan path.
- `ui/AppSearchTest.kt` (21 to 2, K1): Scoring variants, recents, quick-return header and labels went; kept ranking within a group and search offering only the role's menu.
- `ui/CoverageEntitlementTest.kt` (2 to 1, K1): Null-session variant went; kept the per-session entitlement cache that must not carry one session's answer to the next.
- `ui/DataSearchRulesTest.kt` (7 to 2, K3): Formatting, counts and UI offer rules went; kept unified search response decoding (alsoIn object or list) and every result type opening something.
- `ui/DesignerScanAuditTest.kt` (6 to 1, K1): Copy and source-text tests went; kept the scanner withholding Add artisan from accounts that may not create one.
- `ui/designworkshop/DesignerRosterWireTest.kt` (7 to 1, K3): Kept the served roster page decoding (wire shape); dropped framework, UI lookup and constant checks
- `ui/designworkshop/DwAttachmentStatusTest.kt` (9 to 1, K2): Kept the parked upload offering a retry (only way a refused file reaches the server); dropped status-line copy
- `ui/designworkshop/DwBulkPickTest.kt` (12 to 2, K2): Kept created rows (no duplicates, hydrated) and the stage-cap cut; dropped offer rules, copy and three source-text reads
- `ui/designworkshop/DwBulletListFieldTest.kt` (9 to 2, K2): Kept the stored numbered-points codec and the dictation row lock; dropped registry wiring, help copy and keyboard choice
- `ui/designworkshop/DwCollectionDragTest.kt` (14 to 2, K2): Kept dwMovedTo == dwMoveTo on every pair and the move-not-swap case (data/ change removed all dwMoveTo cases); dropped gesture geometry and copy
- `ui/designworkshop/DwDictationKeptTest.kt` (3 to 1, K3): Kept decoding mediaId off the dictate answer; dropped transcript-row display rules
- `ui/designworkshop/DwDocumentCacheTest.kt` (11 to 2, K1): Kept path-traversal refusal and distinct cache names per media id; dropped preview-cache eviction (re-fetchable cache)
- `ui/designworkshop/DwIntakeDestinationsTest.kt` (7 to 3, K2): Kept per-row destination keys, _clientKey then _entryId addressing and blank-key refusal; dropped label copy
- `ui/designworkshop/DwListCapCeilingTest.kt` (7 to 2, K2): Kept growth stops at the ceiling and an over-ceiling list is never truncated; dropped registry premise and notice copy
- `ui/designworkshop/DwMediaCapCeilingTest.kt` (5 to 1, K2): Kept the photo intake append stopping at the declared or default ceiling; dropped constant, registry premise and copy
- `ui/designworkshop/DwParentGroupTest.kt` (27 to 3, K2): Kept no report row lost (costing and shipped registry) and offline local-key grouping; grouping cases are in DwParentGroupParityTest, rest layout
- `ui/designworkshop/DwReferenceCarryParityTest.kt` (15 to 4, K2): Kept bad enum dropped, prose to rich-text doc, wrong-type INT dropped, stale cache never clears typed data; dropped registry bookkeeping
- `ui/designworkshop/DwReferenceHydrationTest.kt` (7 to 4, K2): Kept mapping obeyed, photo as list, filled gallery not replaced, typed correction not reverted; dropped happy-path and report echo
- `ui/designworkshop/DwReferenceScanTest.kt` (29 to 9, K2): Kept wrong-kind, out-of-scope, truncated and wrong-row refusals, absent==forbidden, cached and server picks; dropped copy, code grammar (DwWorkshopCodesTest)
- `ui/designworkshop/DwReportPaginationTest.kt` (27 to 1, K5): Kept every block reaches a preview page and none is abandoned; dropped page-break layout rules and two source-text checks
- `ui/designworkshop/DwSketchChooserSentenceTest.kt` (28 to 5, K2): Kept stage append keeps every other fact, seeded stage claims no read, media shape, media writes one row, row replace keeps other collections
- `ui/designworkshop/DwSketchTraceExportTest.kt` (37 to 2, K1): Kept saved/attached file names never collide and the device path never enters the exported file; dropped format table, copy, web arithmetic
- `ui/designworkshop/DwTraceKotlinExporterTest.kt` (11 to 3, K2): Kept the geometry round trip, the PDF/EPS/DXF bytes test and the out-of-table refusal (exported vector file loses no shape); dropped copy, branding, clamps
- `ui/designworkshop/DwWorkshopPagedListTest.kt` (6 to 1, K6): Kept load-more reaching all 45 workshops (the shipped dead end); dropped search variants, copy and the mainSource text check, so it no longer uses mainSource
- `ui/designworkshop/InspectionGateTest.kt` (12 to 5, K1): Kept exact read set, fail-closed unknown role, admin-only appointing, absent readOnly fails closed, destinations refused; dropped subsets and nav rows
- `ui/designworkshop/ReportCustomSectionTest.kt` (15 to 4, K2): Kept the four paths where a designer's own answers could silently miss the export; dropped order, heading level, style, wording and format cases
- `ui/designworkshop/ReportDocumentTest.kt` (10 to 3, K2): Kept REF resolution online and offline and the cyclic-reference crash guard; rich text in table cells and the unresolvable-REF case are now untested
- `ui/designworkshop/ReportEntityParityTest.kt` (20 to 3, K2): Kept no-answer-lost, seventh column carried, media column not vanishing; dropped ordering, captions, notes and wording (reads no shared fixture)
- `ui/designworkshop/ReportGalleryCaptionTest.kt` (3 to 1, K2): Kept the caption the designer typed reaching the export; dropped label placement cases
- `ui/designworkshop/ReportLossWarningsTest.kt` (19 to 2, K2): Kept the dropped-photo count and both loss notices reaching the caller (no silent loss on export); dropped tally internals, elision copy, variants
- `ui/designworkshop/ReportQuestionnaireAnnexureTest.kt` (17 to 2, K3): Kept server payload to annexure item mapping (K3) and the @QFeature A12 test, the only dr-android A12 marker test_questionnaire_feature_parity scans for
- `ui/designworkshop/ReportQuestionnaireDocxTest.kt` (4 to 1, K5): Kept the one end-to-end test that a recorded answer is in the exported .docx bytes; dropped package-shape and wording variants
- `ui/designworkshop/ReportSourceShippedRegistryTest.kt` (16 to 2, K2): Kept device work never altered by the merge and device deletions never resurrected, on the real registry; server fill and failed read stay in ReportSourceTest
- `ui/designworkshop/ReportSourceTest.kt` (11 to 3, K6): Kept shipped empty-export defect, provenance-only stage still filled from server, failed read keeping device data; local-wins stays in ShippedRegistry
- `ui/designworkshop/ReportTemplateDocumentTest.kt` (32 to 2, K2): Kept the two never-silently-drop guards (unknown stage printed and reported; every special section drawn or declared); dropped settings, cover, charts, maps
- `ui/designworkshop/ReportTranscriptAnnexureTest.kt` (5 to 2, K3): Kept the only StageListDto transcript decode (K3) and the end-to-end test that held transcripts reach the export; dropped the gate, copy and ledger cases
- `ui/designworkshop/ReportUnresolvedMediaTest.kt` (7 to 1, K6): Kept the regression where the photographic annexure vanished and the file now states the missing photographs; dropped wording and callback variants
- `ui/designworkshop/ReportValueFormatTest.kt` (10 to 2, K2): Kept a negative amount keeping sign and digits and an unparseable date printed as stored (value never lost); dropped formatter variants
- `ui/designworkshop/WorkshopViewerAdminGateTest.kt` (5 to 3, K1): Kept the exact require_admin set, signed-out refusal and unknown-role refusal (only test of mayAdministerViewers); dropped subset cases
- `ui/DimensionUnitsTest.kt` (9 to 1, K2): Input-parsing and edge variants went; kept the stored cm/inch conversion table test, cut from 17 rows to 3 representative rows.
- `ui/DirectorateTiersTest.kt` (6 to 3, K1): Rank constants (pinned by FieldPermissionsTest), labels and positive floor grants went; kept not-admin, no create/inspect, inspector data refusal.
- `ui/DiscardDropsDraftTest.kt` (8 to 5, K2): Source-text checks and the disk-full UX case went; kept discard dropping the draft, leave-without-prompt keeping it and the draft write gate.
- `ui/DwInductionFlusherTest.kt` (3 to 2, K2): Nothing-held no-op went; kept the queue pass held during the password gate and replayed once it clears.
- `ui/DwInductionOwnerTest.kt` (3 to 1, K1): Ask-kind and signed-out variants went; kept a card scanned by one account never being redeemed under the next account.
- `ui/DwJoinCardTest.kt` (25 to 8, K3): Dispatch/check duplicates of ScanDispatchTest fixture, copy and status tests went; kept print round trip, evidence body, boot mark and queue merge.
- `ui/DwWorkshopJoinTest.kt` (14 to 1, K2): Note, span and sentence copy plus merge duplicates of DwJoinCardTest went; kept two workshops never merging into one queued row.
- `ui/FieldPermissionsTest.kt` (8 to 4, K1): Single-role subsets of the set test went; kept the design-workshop role set, nav gating, rank ladder and content-admin set.
- `ui/IslandBottomNavTest.kt` (22 to 1, K1): Slot split, active state, label and sizing tests went; kept the every-role check that nothing is lost behind More and nothing refused appears.
- `ui/ListReachTest.kt` (8 to 3, K5): Helper, copy and constant tests went; kept reaching the last of 231 records, reading every page and keeping what was read when a page fails.
- `ui/OtpCodeTest.kt` (8 to 2, K1): Labels, refusal of odd keys, backspace, TalkBack and shake went; kept typing six digits and pasting a code into the 2FA box.
- `ui/PasswordSetupCopyTest.kt` (59 to 11, K1): Copy and token-parse variants went; kept the password gate, set-password link host check, token parse, hint header, length rules, unconfirmed change.
- `ui/PreferencesSyncTest.kt` (4 to 3, K2): Unreadable-server-time variant went; kept the last-writer-wins rule for queued preference changes.
- `ui/ProgressIndicatorSourceTest.kt` (4 to 1, K7): Kept the banned-API guard (no direct Material progress indicator outside FieldProgress); colour contrast checks went; convert to a lint rule later
- `ui/questionnaires/QuestionnaireAnswerTextTest.kt` (16 to 7, K2): Kept answer storage round trips, structure detection, broken-JSON fallback, take append and offer merge; dropped variants those cover
- `ui/questionnaires/QuestionnaireDeleteRuleTest.kt` (4 to 3, K1): Dropped a source-text test; kept delete role gates and questionRemovalRetires (sole data-loss guard, kept whole with its source lines)
- `ui/questionnaires/QuestionnaireEditRevealTest.kt` (15 to 2, K5): UI disclosure variants; kept one reveal case (typed answer plus section take) and recorded answers staying visible when boxes are hidden
- `ui/questionnaires/QuestionnaireMergeOfferTest.kt` (12 to 2, K2): Kept the merge offer targeting the holder and no merge offered for other refusals; dropped wording, plurals and conflict-report copy
- `ui/questionnaires/QuestionnaireTranscriptDocumentTest.kt` (6 to 3, K2): Kept transcript download filename safety (illegal characters, empty name, length cap); dropped cosmetic collapse, emoji edge and constants
- `ui/questionnaires/QuestionnaireTranscriptsTest.kt` (20 to 7, K2): Kept transcript-into-answer rules that never overwrite typed text, section key parity and offer append; dropped edited-flag labels, copy, constants
- `ui/questionnaires/QuestionnaireTrashTest.kt` (3 to 1, K3): Kept trash rows decoding the server's shapes; dropped copy and a source-text check of routes and gates
- `ui/questionnaires/QuestionnaireWorkshopPickerTest.kt` (4 to 1, K6): Kept the granted workshop past page one being offered (dead-end picker regression); dropped label copy, request count and untitled edge
- `ui/QuickSearchCraftsTest.kt` (5 to 2, K5): Request-routing variants went; kept crafts listed beside records (happy path) and a failed craft lookup keeping the record results.
- `ui/RecordDangerZoneTest.kt` (4 to 2, K1): Copy and source-text tests went; kept delete visible only to content admins and to no other role.
- `ui/RecordDerivationTest.kt` (10 to 3, K2): Boundary variants went; kept future date derives nothing, the anniversary boundary and the server's leap-day reading.
- `ui/RecordEditHistoryRedactionTest.kt` (17 to 3, K1): Placeholder, copy and formatting tests went; kept Aadhaar and container redaction and the sole guard tying SERVER_MASKED_FIELDS to backend identity keys.
- `ui/RecordMeasureFieldTest.kt` (17 to 3, K2): Rounding, label and target-order tests went; kept product/tool dimensions mapping to request columns and the unitless height exclusion.
- `ui/RecordOpenTest.kt` (10 to 3, K1): Source-text, label and view-only tests went; kept Update gating for signed-out, manager-gated and field records.
- `ui/RecordPickersTest.kt` (29 to 5, K2): Variants, sorting and copy went; kept English name not overwritten, craft deselect dropping only its artisans, off-page links kept.
- `ui/RecordProseTest.kt` (12 to 6, K1): Copy and formatting tests went; kept no server dictation from record forms and the prose storage round trip, legacy JSON and braces cases.
- `ui/RosterFilterWireTest.kt` (39 to 4, K3): Copy, sort UI, notices and source-text went; kept default request sends no filter, per-route keys, row decode and every filter reaching the wire.
- `ui/SearchReachTest.kt` (10 to 2, K5): Variants and copy went; kept quick search paging to its 31st record and data search paging 649 matches to the end.
- `ui/SmokeFixesFollowUpTest.kt` (10 to 1, K2): Banner, admin-view, copy and source-text tests went; kept which failures count as server-down so saves queue offline.
- `ui/StaticCheckboxSourceTest.kt` (3 to 1, K7): Kept the banned-API guard (no animated Material checkbox outside FieldCheckbox); tick geometry and animation words went; convert to a lint rule later
- `ui/StaticControlsSourceTest.kt` (3 to 1, K7): Kept the banned-API guard (no animated Material radio or switch outside the Field primitives); thumb geometry and animation words went; convert to a lint rule later
- `ui/TwoStepSwitchTest.kt` (10 to 4, K1): Copy and toggle duplicates went; kept 2FA never shown on before the server says so, setup surviving the authenticator trip, and status decode.
- `ui/TwoStepVerificationTest.kt` (8 to 3, K1): Negatives, key grouping, QR SVG and backend source-text went; kept authenticator vs recovery code detection and the otpauth URI guard.
- `ui/UsageConsentCopyTest.kt` (19 to 2, K1): Copy, formatting and notice tests went; kept the consent gate reading the server boolean and an unknown state never shown as granted.
- `ui/WorkshopOptionsTest.kt` (34 to 1, K2): Copy, status words and sort order went; kept a stored workshop absent from the list keeping its row so a save does not drop it.
- `ui/WorkshopPickerTest.kt` (32 to 4, K2): Source-text, web parity, copy and defaults went; kept existing-record routing, stored routing, retired programme and offline cache fill.

### Kept whole (26)

- `data/AadhaarAtRestTest.kt` (9, K1): Aadhaar sealed at rest in outbox and form drafts, withheld without a keystore, retype unholds; sole guard of Aadhaar-at-rest
- `data/ArtisanCardCodeTest.kt` (6, K3): shared/artisan-card-vectors.json check+parse vectors, DPW1 routing, offline register match, cache keeps card, pending card offline
- `data/ArtisanFormContractTest.kt` (4, K3): shared/artisan-form-contract.json value, refusal vectors and month options; old outbox entry replays without formContract
- `data/BackgroundSyncRetryTest.kt` (1, K2): A take queued mid-pass gets its own sync pass, offline included; no other guard
- `data/DwAnalysisParityTest.kt` (2, K3): Kotlin analysis payloads match the Python golden (dw-analysis-expected.json); cost heads match the shipped registry asset
- `data/GatewayRetryTest.kt` (2, K2): Lost connections retried and counted; app-cancelled calls neither retried nor reported offline
- `data/NamingTest.kt` (13, K7): Owner naming guard against shared/naming-golden.json and session-title.json
- `data/OutboxReplayEndToEndTest.kt` (3, K2): Lost create answer replays into one record with its photo, key-reuse recovery, keys minted on fresh queue entries
- `data/RequestContractFixturesTest.kt` (1, K3): Protected. Writes every request body the app sends for the backend contract check
- `data/TokenStoreSealingTest.kt` (6, K1): Token never stored plain, legacy token sealed, unreadable dropped, unavailable keystore keeps it, real sealer never throws
- `data/UploadLandingTest.kt` (2, K2): A 409 for a file missing from storage re-sends the upload and no other refusal does
- `data/WorkshopDraftOwnerStampTest.kt` (2, K1): Offline draft edits are stamped with and keep the account that made them
- `explorer/ExplorerClientGuardsTest.kt` (5, K1): Other apps cannot bind the audio session; media/bundle links ask first. Its two source checks are the sole guards that both K1 rules are wired
- `explorer/ExplorerNotificationIntentsTest.kt` (3, K1): Only explicit immutable pending intents and a non-exported file-action activity; its source and manifest checks are the sole guards of these rules
- `explorer/SharedExplorerTreeTest.kt` (2, K3): Sole guard of shared/android-explorer.sha256 and DR/FR parity of the explorer tree; explorer_android.py --check does not run in CI
- `questionnaire/data/ApiClientEncodingTest.kt` (7, K3): Request bodies for presign, complete, session create/patch, answers, consent and recording patch, and the session read, against the server's shape
- `questionnaire/data/MissingOutboxFileTest.kt` (1, K2): A queued take whose file is gone fails cleanly into the tray and is never presigned or completed
- `questionnaire/data/OutboxAadhaarAtRestTest.kt` (3, K1): Aadhaar never in clear in the outbox file, reads back for sending, outbox kept out of every backup (stricter than the portal copy)
- `questionnaire/data/OutboxIdempotencyTest.kt` (2, K2): Retries reuse one idempotency key and the frozen body; keys survive a store round trip
- `questionnaire/data/QuestionnaireRoutesTest.kt` (8, K3): Retrofit paths, queries and bodies for restore, researchers, history, removed takes, review approve/return, merge, form-for, transcribe
- `report/DocxMediaStreamingTest.kt` (2, K5): Report export: photos re-read at write time (memory regression) and a photo that vanishes costs one picture, not the report
- `ui/AppSearchRecordingsTest.kt` (2, K3): Recordings search hit opening the filtered list (E5) and media chip decode (E1); E1 marker's only other carrier is androidTest RecordingChipsUiTest.
- `ui/designworkshop/DwParentGroupParityTest.kt` (1, K3): Runs dwParentGroups over the 16 server-answered cases in src/test/resources/dw-parent-group-cases.json
- `ui/designworkshop/DwStageSliceTest.kt` (2, K3): Runs the Kotlin stage slice/splice over shared/report-parity/stage-slice-vectors.json, the web/Android contract vectors
- `ui/FormPrimitivesRuleTest.kt` (3, K7): Owner's form-primitives rule as a banned-API guard: no bare Material Switch, no ON/OFF wording, every date field is the CalendarField; convert to a lint rule later
- `ui/questionnaires/QuestionnaireAnswerSaveTest.kt` (2, K3): Save reply decodes the server's per-item shape; accepted answers are kept and each refusal is pinned to its question

### Kept helpers (7)

- `data/InMemoryContext.kt`: Fake Context/prefs for AadhaarAtRest, TokenStoreSealing, OutboxReplayEndToEnd, InspectionNotesSync and 10 more tests (full list in report)
- `explorer/ExplorerFeature.kt`: Explorer @QFeature annotation used by ExplorerEngineTest, ExplorerFiltersTest, ExplorerLinksTest, ExplorerPartsTest and other explorer unit tests
- `explorer/FakeExplorerApi.kt`: Fake ExplorerApi used by ExplorerEngineTest, ExplorerResumeTest, ExplorerStateTest and ExplorerTablesStateTest
- `QFeature.kt`: Root QFeature annotation imported by data/QuestionnaireFormsLibraryTest, data/TranscriptRefineWireTest, ui/designworkshop/ReportQuestionnaireAnnexureTest
- `QLiveSource.kt`: Used by InterviewDictationSubjects, InterviewOwnedAnswers, QueuedAuthoringMessage, ReportStoresAccountScope, RecordDangerZone, QuestionnaireDeleteRule tests
- `questionnaire/data/FakeSessionTransport.kt`: Fake SessionTransport and testClip used by the Outbox*, GuestRespondent, QrJoin, RecordByRace, TypedAnswers, UploadUrlExpiry and SessionV2Features tests
- `questionnaire/QFeature.kt`: Questionnaire @QFeature annotation used by most questionnaire/data, questionnaire/ui and recording unit tests

### Not touched (8)

- `data/RichTextFilledParityTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/ArtisanAnswerPanelTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/DesignerProfileScreenTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/DwStageHelpDictateTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/RichTextEmitContractTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/RichTextInlineImageTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/RichTextOpsSelfCheckTest.kt`: Contains RichText; left for the RichTextEditor migration
- `ui/designworkshop/RichTextStructuralGuardTest.kt`: Contains RichText; left for the RichTextEditor migration

## App instrumented tests

Paths are under `android/app/src/androidTest/java/com/designprototype/workshop/`.

### Deleted (45)

- `DataMessageActivityTest.kt` (2): Saved-view error banner wording on a deep link; not a critical journey. FR keeps its own workflow-named copy; this DR file is not mirrored
- `DwAsrEngineProbeTest.kt` (1): Device probe: reads /data/local/tmp/dwasr and logs measurements; no workflow names it
- `DwAsrIndicProbeTest.kt` (1): Device probe: reads /data/local/tmp/dwic, logs NOT STAGED when absent; no workflow names it
- `DwAsrModelTransferProbeTest.kt` (3): Probe against a live Hugging Face host and sideloaded files, skips via assume; JVM DwDownloadTest covers resume planning
- `DwDeviceTierProbeTest.kt` (1): Device probe that only logs DWTIERPROBE readings; asserts nothing
- `DwLanguagePackProbeTest.kt` (1): Device probe that only logs DWPACKPROBE speech-engine answers
- `DwTier2RowProbeTest.kt` (1): Device probe that only logs DWTIER2PROBE rows and file hashes
- `DwTier2RuntimeProbeTest.kt` (1): Logging probe (DWTIER2PROBE, NOT STAGED path) for the LiteRT-LM tier-2 runtime; no workflow names it
- `explorer/ExplorerAudioExpandUiTest.kt` (1): Size and length caption plus a save-callback click
- `explorer/ExplorerLargeTextUiTest.kt` (2): Text clipping and button stacking at font scale 2
- `explorer/ExplorerMarksUiTest.kt` (1): Badge mark centring and size in dp
- `explorer/ExplorerNavigationTest.kt` (9): Back, restore, tablet pane drag and deep-link navigation. Paging to the last record is kept in ExplorerScreenUiTest
- `explorer/ExplorerSheetsUiTest.kt` (9): Sheet callbacks and copy. JVM ExplorerEngineTest covers free-space and download logic
- `explorer/ExplorerSortUiTest.kt` (2): Sort sheet UI and remembered choice; JVM ExplorerSortTest covers the sort contract
- `explorer/ExplorerVideoErrorUiTest.kt` (3): Playback error wording, retry/open/download callbacks and a trivial code-to-line map
- `QFeature.kt` (0): Root-package QFeature annotation; no androidTest file uses it, before or after this prune (others use the explorer or questionnaire copies)
- `questionnaire/AccordionScrollUiTest.kt` (2): Accordion scroll position and equal-width record/upload pair
- `questionnaire/CoverageDotUiTest.kt` (3): Long-press full name and dot tap routing; UI only and not a critical journey
- `questionnaire/DockRecorderUiTest.kt` (3): Dock labels, pair widths and answered-by sheet copy
- `questionnaire/ListRestoreUiTest.kt` (2): Scroll and search restore after back; UX state, not a critical journey
- `questionnaire/portal/SessionReadersUiTest.kt` (1): Completeness line wording; JVM SessionReadersTest covers the data
- `questionnaire/QuestionnaireHomeOpensUiTest.kt` (1): Home open and battery prompt; InterviewShotsTest drives home and new session on device against the CI backend
- `questionnaire/QuestionnaireSessionUiTest.kt` (9): Lock, tray, take-sheet and grid callbacks and copy. Session start to outbox stays in SessionStartSheetFieldsUiTest; JVM covers the rules
- `questionnaire/RecordingChipsUiTest.kt` (1): Chip labels and chip-to-filter UI; JVM RecordingFiltersTest covers filter matching
- `questionnaire/SectionFocusUiTest.kt` (1): Section tint and empty-section copy
- `questionnaire/TakesInPlaceUiTest.kt` (12): In-place take open/collapse UX driven by the test harness's own state; not a critical journey
- `questionnaire/UploadDuplicatesUiTest.kt` (1): Duplicate-row wording; duplicate skipping is kept in UploadSheetUiTest and the upload-AndroidDuplicates shots
- `questionnaire/WholeSessionUiTest.kt` (5): Whole-session block layout, copy and harness-driven reveal; whole-session shots stay in UploadFeedbackShotsTest
- `ToolRowLabelDeviceTest.kt` (2): Label formatting of a pure function; JVM ToolArtisansHeadFirstTest covers head-first order
- `TopBarScanDeviceTest.kt` (1): Scan sheet opens and offers Open. JVM ScanDispatchTest runs the shared fixture; only FR's own copy is workflow-named
- `TopBarScanRealLookupDeviceTest.kt` (3): Offline card-scan labels; JVM ArtisanCardCodeTest covers cached-register match and pending label, ScanDispatchTest the dispatch
- `transcript/MediaTranscribeUiTest.kt` (10): Transcribe checkboxes, switch card and karaoke UI; backend requires master admin and 409s an unconfirmed backfill (tested)
- `transcript/TranscriptDataUiTest.kt` (4): Data panel rows and download callbacks against a fake backend
- `transcript/TranscriptReadingUiTest.kt` (8): Reading mode, marks, bubbles and auto-follow UX
- `transcript/TranscriptViewerUiTest.kt` (7): Header copy, tabs, clipboard; JVM TranscriptContractTest checks copy-all and copy-selected against the shared fixture
- `ui/ArtisanSectionFocusUiTest.kt` (2): Focused-section marker and empty-section copy
- `ui/AudioPlayerRecordingUiTest.kt` (2): Player time label after switching source plus a trivial key function
- `ui/CompletionCellMarkUiTest.kt` (5): Icon centring and glyph absence
- `ui/CoverageMapUiTest.kt` (4): Map pinch, scroll and switch gestures; not a critical journey
- `ui/DarkContrastUiTest.kt` (2): Content colour luminance in dark and light themes
- `ui/DrawerFontScaleShotsTest.kt` (3): Drawer layout at font scales; AndroidDrawer is not an approved board and no workflow asserts it
- `ui/ListReachUiTest.kt` (2): Show-more reach through a test-local list; JVM ListReachTest covers ListReach and readEveryPage
- `ui/StaticControlsUiTest.kt` (4): Checkbox animation frames, tick geometry, select-all copy and drawer reach at font scale 2
- `ui/StaticRadioSwitchUiTest.kt` (2): Switch and radio animation frames
- `ui/TopSearchReturnUiTest.kt` (1): Back-to-search restores query without keyboard; UX state built in the test harness

### Trimmed (23)

- `DwCustomSectionStoreDeviceTest.kt` (8 to 3, K2): Only test of this store. Kept the atomic replace, corrupt-file-reads-as-unknown and path-traversal tests; dropped the round-trip and variant tests
- `DwStageAuthorityDeviceTest.kt` (8 to 3, K2): Kept the on-flash draft migration tests; fold, unsent-deletion and refusal checks are duplicated by JVM StageAuthority/DwUnsentDeletion/DwStageRefusal
- `DwTraceOrtProbeTest.kt` (5 to 2, K5): Only device check that the reduced ORT AAR runs TEED through the pipeline and coexists with sherpa. Kept those two; dropped the subsumed steps
- `explorer/ExplorerBackgroundDownloadTest.kt` (3 to 1, K2): Kept the device check that a download keeps running in the background. Task-to-back is a duplicate; JVM ExplorerEngineTest covers cancel
- `explorer/ExplorerFiltersUiTest.kt` (12 to 1, K5): Kept one filter-search happy path. Tree, Facets, Spy and FACETS stay because DesignShotsTest uses them
- `explorer/ExplorerRealRetrofitTest.kt` (4 to 1, K5): FR workflow-named and mirrored. Kept the real-Retrofit open-and-settle test (no request loop); dropped layout, back-stack and copy variants
- `explorer/ExplorerScreenUiTest.kt` (27 to 2, K5): Kept paging to the last record and the report-export happy path (7-day share link). The rest are copy, layout, UX or JVM-covered
- `explorer/ReportOptionsSheetUiTest.kt` (3 to 1, K5): Kept the report-export failure path: filters that leave nothing are caught before download. JVM ReportFiltersTest is gone; copy and switch variants dropped
- `explorer/shots/DesignShotsTest.kt` (31 to 11, K8): Kept approved-board phone/tablet shots and every shot design-fidelity.yml asserts. Dropped dark/font2 copies and unboarded Sort/Filters
- `explorer/shots/ScreensShotsTest.kt` (44 to 19, K8): One shot per approved board and board state (States, AudioPlayer browsing, WorkshopOverview phone/tablet). Dropped dark/font2 copies of light boards
- `explorer/shots/TicksShotsTest.kt` (4 to 2, K8): Kept include-phone and marks, which design-fidelity.yml asserts; the tablet and dark copies are not boards and not asserted
- `language/SpokenLanguageUiTest.kt` (4 to 1, K3): Kept the real-Retrofit retranscribe call (POST path and spokenLanguage body, contract v4); picker UI dropped
- `legacyclips/LegacyClipsDeviceTest.kt` (4 to 2, K5): Real-mic record/upload journey: two takes survive backgrounding and upload once with no delete, plus mic contention keeps the first take. Variants dropped
- `questionnaire/CoverSectionsUiTest.kt` (3 to 1, K2): Kept the multi-section upload: targets for every chosen section and submit gated on one. Nothing else covers SectionCover.targets; callback tests dropped
- `questionnaire/FilterSheetSwipeUiTest.kt` (2 to 1, K8): Workflow-named. Kept the swipe test that writes AndroidFilterSheet 1-3, which design-fidelity.yml asserts; the sixty-option scroll variant dropped
- `questionnaire/HomeFabClearanceUiTest.kt` (3 to 2, K8): Workflow-named. Kept the sessions and forms tests, whose shots are asserted; the font2 variant is not
- `questionnaire/ReviewScreenUiTest.kt` (2 to 1, K5): Kept the review-and-finish failure path that surfaces un-uploaded and two-take items; JVM ReleaseGaps/SessionScreenModels are gone. Menu order is layout
- `questionnaire/SessionPlaceFieldUiTest.kt` (4 to 3, K2): Workflow-named. Kept the phone/tablet shots and the edit dialog that sends clearLocation (JVM SessionPlacePinTest is gone); font2 dropped
- `questionnaire/SessionStartSheetFieldsUiTest.kt` (4 to 2, K3): Kept start-session-to-outbox (location, crafts, recordBy body) and the late-consent race; the TalkBack and granted-consent variants are duplicates
- `ui/ContentAdminDeleteUiTest.kt` (7 to 1, K2): Kept delete-only-after-confirm on the record danger zone; JVM RecordDangerZoneTest covers who sees it
- `ui/DataSearchReachUiTest.kt` (12 to 1, K5): Kept the one search-journey test: top search to Show all to the last of 31 records. Variants and keyboard checks dropped
- `ui/designworkshop/TraceScaleShotsTest.kt` (5 to 4, K8): Workflow-named. Kept the four AndroidTraceScale shots design-fidelity.yml asserts; the dark copy is not asserted
- `ui/MaskedFieldsUiTest.kt` (5 to 2, K1): Workflow-named. Kept password-stays-hidden (privacy) and the shots test design-fidelity.yml asserts; formatting cases dropped

### Kept whole (8)

- `explorer/capture/NotificationShotTest.kt` (1, K8): Lock-screen notification shot for the approved AndroidAudioPlayer board; design-fidelity runs the capture package
- `explorer/shots/FileActionsShotsTest.kt` (4, K8): All four AndroidFileActions shots (phone, 840, tablet, font2) are asserted by design-fidelity.yml
- `LearnedModelsShotsTest.kt` (6, K8): Workflow-named; all six AndroidLearnedModels shots are asserted by design-fidelity.yml
- `questionnaire/portal/InterviewShotsTest.kt` (28, K8): Named by scripts/ci/interview_device.sh. Both workflows assert every interview and takes board in both themes, so each test is needed
- `questionnaire/TakesInPlaceShotsTest.kt` (14, K8): Workflow-named; all 14 takes-* shots are asserted by design-fidelity.yml
- `questionnaire/UploadFeedbackShotsTest.kt` (21, K8): Workflow-named; all 21 whole/upload/recordings shots are asserted by design-fidelity.yml
- `questionnaire/UploadSheetUiTest.kt` (1, K5): Upload journey: a server duplicate is flagged and skipped, the button counts only what uploads, and submit gates on a target
- `ui/designworkshop/CleanPhotoShotsTest.kt` (8, K8): Workflow-named; all eight clean-AndroidCleanPhoto shots are asserted by design-fidelity.yml

### Kept helpers (8)

- `explorer/ExplorerFeature.kt`: QFeature annotation for the explorer package; used by ExplorerBackgroundDownloadTest, ExplorerFiltersUiTest, ExplorerScreenUiTest, ReportOptionsSheetUiTest
- `explorer/MainThreadCalls.kt`: Used by ExplorerRealRetrofitTest and ui/DataSearchReachUiTest (FR: its own ExplorerRealRetrofitTest and DataSearchReachUiTest)
- `explorer/portal/DesignSearch.kt`: DesignRecordSearch and DesignUnifiedSearch used by explorer/shots/ScreensShotsTest
- `explorer/portal/DesignTheme.kt`: Used by NotificationShot, DesignShots, FileActionsShots, ScreensShots, TicksShots, TakesInPlaceShots, UploadFeedbackShots, CleanPhotoShots
- `explorer/shots/DesignBoards.kt`: Board fixtures used by DesignShotsTest, NotificationShotTest, ExplorerFiltersUiTest, ScreenBoards, TakesInPlaceShotsTest
- `explorer/shots/ScreenBoards.kt`: Screen fixtures used by ScreensShotsTest, FileActionsShotsTest, TicksShotsTest
- `explorer/shots/ScreenNotifications.kt`: NotificationPreviews used by ScreensShotsTest (androidDownloads)
- `questionnaire/QFeature.kt`: Used by InterviewShotsTest, ReviewScreenUiTest, SessionStartSheetFieldsUiTest, TakesInPlaceShotsTest, UploadFeedbackShotsTest, UploadSheetUiTest

## Trace engine modules

Paths are under `android/core-*/src/test/java/com/offlinetracer/*/`, shown as `core-<module>/<file>`.

### Deleted (38)

- `core-export/BmpEncoderTest.kt` (4): BMP is on both apps' not-offered list (DW_TRACE_NOT_OFFERED, FR TraceExport); no user can export one
- `core-export/DxfWriterTest.kt` (4): DXF bytes pinned to the web's by ExportConformanceTest (web spec checks structure); units/extent by assertPhysical; DXF has no metadata branch
- `core-export/ExporterTest.kt` (12): Enum metadata, refusal wording, dispatch and size options the apps never pass (width/height 0, scale 1); vector bytes pinned by ExportConformanceTest
- `core-export/ExportFormatDeliveryTest.kt` (10): Enum properties, labels and consequence copy of ExportFormat
- `core-export/SvgExportTest.kt` (6): SVG bytes pinned by ExportConformanceTest; scaleXY/scaleDocument only run for size options the apps never pass
- `core-export/TiffEncoderTest.kt` (6): TIFF is on both apps' not-offered list; no user can export one
- `core-export/TrueScaleTest.kt` (12): Scale composition, invalid scales and mm sizes pinned by ExportConformanceTest; engine-rectify refusal covered by DR/FR app ExportScaleTest
- `core-imaging/ClassifyTest.kt` (23): Classifier record and suggestion compared per fixture by ConformanceTest against the web
- `core-imaging/ColorTest.kt` (17): Colour math pinned by ParityTest (toGray, linear, Lab) and every fixture's grayscale/chroma stage in ConformanceTest
- `core-imaging/ComponentsTest.kt` (16): Labelling and cleanup pinned by ParityTest and the blobs stage (speckle-cleanup); lone-pixel removal runs on line-impulse salt-and-pepper
- `core-imaging/ContrastTest.kt` (25): CLAHE, equalize, stretch, histogram pinned by ParityTest and the contrast stage of ConformanceTest
- `core-imaging/ConvolveTest.kt` (25): Blur, gradients, laplacian pinned by ParityTest and every fixture's stages in ConformanceTest
- `core-imaging/DenoiseTest.kt` (16): Bilateral/median/anisotropic pinned by ParityTest and the noise fixtures (gauss, impulse, median, anisotropic) in ConformanceTest
- `core-imaging/DistanceTest.kt` (9): Euclidean distance pinned by ParityTest and the distance stage of ConformanceTest (jpeg-blocking, tight-turns)
- `core-imaging/EdgeTest.kt` (22): Canny, DoG/XDoG, LoG, flow pinned by ParityTest and the edge-engine fixtures in ConformanceTest
- `core-imaging/FftTest.kt` (10): FFT is internal to spectral saliency and noise; exercised end to end by the matte and noise fixtures in ConformanceTest
- `core-imaging/GeometryTest.kt` (26): Homography/warp/document quad pinned by the perspective-page fixture; the apps do not call Geometry directly
- `core-imaging/MorphologyTest.kt` (14): Morphology pinned by ParityTest and the morphology stage of ConformanceTest
- `core-imaging/PageCornerGuessTest.kt` (9): Corner guess only pre-places marks the user can drag; not K1-K3 (FR also deleted TracePageStraightenTest on the same ground)
- `core-imaging/PageRectifyTest.kt` (19): Covered through the app wrapper by DR DwSketchRectifyTest's 6 kept tests (bow-tie, collinear, straighten, ceiling, Sauvola, plates)
- `core-imaging/ResampleTest.kt` (14): Resize pinned by ParityTest and the downscale stage of ConformanceTest
- `core-imaging/ThinningTest.kt` (21): Zhang-Suen, Guo-Hall, pruning, bridging pinned by ParityTest and the skeleton/prune/bridge stages in ConformanceTest
- `core-pipeline/BatchTest.kt` (11): Batch has no caller in either app
- `core-pipeline/ChromaFlattenTest.kt` (4): Chroma and flatten pinned by motif-colour-noise and the uneven-* fixtures; clean photo lighting by ConformanceTest cleanPhoto
- `core-pipeline/ColourRegionsTest.kt` (6): Colour fixtures pinned by ConformanceTest (exact paths/nodes, IoU 0.999) and the colour-regions export case
- `core-pipeline/ParamsTest.kt` (19): Clamps, defaults and ranges pinned by PresetsGoldenTest (low/high extremes vs web); JSON round trips are kotlinx behaviour
- `core-pipeline/PreviewTest.kt` (18): Pipeline.runPreview/Preview has no caller in either app; apps preview by lowering workingLongEdge
- `core-pipeline/ProjectTest.kt` (17): ProjectCodec (.otproj) is on both apps' not-offered list; nothing saves or opens a project
- `core-pipeline/StagesTest.kt` (33): Per-stage outputs and notes compared per fixture by ConformanceTest; stage list by trace_engine_pairing.py; assemble by PipelineTest
- `core-pipeline/StylesTest.kt` (14): The twenty styles, groups and params pinned by PresetsGoldenTest
- `core-pipeline/SubjectTest.kt` (24): Subject box and crop pinned by the flat-motif-matte crop fixture in ConformanceTest
- `core-pipeline/TilingPlanTest.kt` (16): Tiling runs only above 4096 px working edge (default 2048); the large-tiled fixture pins the tiled trace against the web
- `core-vector/BezierFitTest.kt` (9): Curve fitting pinned by ParityTest (bezierFit.toD) and the corners/curves fixtures in ConformanceTest
- `core-vector/Boolean2DTest.kt` (12): Boolean2D has no caller in main code
- `core-vector/PathTest.kt` (24): VecPath equality, flattening and transforms; data-class and helper behaviour exercised by every conformance and export case
- `core-vector/SvgPathDataTest.kt` (17): SvgPathData.parse has no caller in main code; toD output pinned by ParityTest and SVG export hashes
- `core-vector/SvgWriterTest.kt` (17): SVG writer bytes, mm sizing and layers pinned by ExportConformanceTest; layer names are app constants
- `core-vector/VectorizeTest.kt` (13): Vectorise pinned by ConformanceTest, incl. pen-hooks no-self-crossing expect block

### Trimmed (14)

- `core-export/EpsWriterTest.kt` (5 to 1, K2): Kept DSC header check: it alone covers includeMetadata=false, the apps' option; conformance hashes only the metadata variant
- `core-export/PdfWriterTest.kt` (5 to 1, K2): Kept xref check: only test of a PDF written with includeMetadata=false, as both apps export; rest pinned by ExportConformanceTest
- `core-export/PngEncoderTest.kt` (9 to 4, K2): PNG is offered by both apps, outside conformance; kept chunk/CRC order, IHDR, RGBA round trip and pHYs (apps write dpi 72); encodeGray unused
- `core-imaging/MatteTest.kt` (33 to 1, K4): Kept the 600x600 border-flood crash guard (fixtures flood at most 320x240, photos 2048+); matte math pinned by the matte fixtures
- `core-imaging/ParallelBitIdentityTest.kt` (13 to 12, K4): Keeps 1-vs-8-thread bit identity, which one CI conformance run cannot see; dropped the sub-grain sizes that run inline anyway
- `core-imaging/ParallelTest.kt` (14 to 1, K4): Kept: a failure in a pool worker (e.g. OOM, which the apps catch) reaches the caller and does not break every later trace
- `core-imaging/ThresholdTest.kt` (19 to 1, K4): Kept the 512x512 hysteresis stack guard (Canny fixtures are 200x150); thresholds pinned by ParityTest and the binarise stage
- `core-pipeline/CleanPhotoTest.kt` (5 to 1, K3): Kept report test: its JSON keys are the derivation the backend's media_derivation.py reads; noise estimate/plan pinned by noise fixtures
- `core-pipeline/EdgeModelTest.kt` (14 to 1, K5): Kept the failure path: a learned model that throws falls back instead of failing the trace; happy path is ModelConformanceTest
- `core-pipeline/PipelineTest.kt` (34 to 2, K4): Kept: downscaled trace returns source coordinates (every photo; fixtures never downscale) and mid-trace cancel; rest pinned by conformance or dead
- `core-pipeline/ResourcesTest.kt` (3 to 1, K1): Kept image-bomb refusal (apps call decodeRefusal first); memoryRefusal kept in FR TraceRuntimeTest; WorkingSet peaks pinned by ConformanceTest
- `core-pipeline/SubjectsTest.kt` (29 to 1, K4): Kept: auto never overwrites a hand-tuned knob (Knobs.restore, also the apps' preset path); subjects pinned by PresetsGoldenTest
- `core-vector/RasterTest.kt` (15 to 3, K2): Raster.render is the PNG export path, unreached by conformance; kept fill-rule holes, stroke outline and render over background
- `core-vector/SimplifyTest.kt` (19 to 1, K4): Kept the depth-5000 Douglas-Peucker stack guard (fixture paths are short); simplify pinned by ParityTest and the vectorise stage

### Kept whole (6)

- `core-models/ModelConformanceTest.kt` (6, K4): Learned-model conformance vs PyTorch; :core-models:test and its log are read by trace-models-conformance.yml
- `core-pipeline/BenchTest.kt` (2, K4): Named by trace-bench-private.yml; benchmark against baseline and the private corpus run
- `core-pipeline/ConformanceTest.kt` (3, K4): Kotlin conformance runner over every fixture and the clean-photo cases; pinned by trace_engine_pairing.py and regenerate.py and kept whole as a parity file
- `core-pipeline/ExportConformanceTest.kt` (2, K4): Tooling pin: export bytes equal the web's, physical sizes, invalid scales, traced scale composition
- `core-pipeline/ParityTest.kt` (4, K4): Per-function parity with the web engine over the shared fixtures; kept whole as a parity file
- `core-pipeline/PresetsGoldenTest.kt` (7, K4): Tooling pin: enums, limits, defaults, ranges, styles and subjects equal presets.golden.json

### Kept helpers (2)

- `core-export/Fixtures.kt`: Used by PngEncoderTest (image), PdfWriterTest and EpsWriterTest (document, emptyDocument); keeps core-export with tests
- `core-models/StageSummary.kt`: Used by ModelConformanceTest
