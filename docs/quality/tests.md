# Web test pruning, 2026-12-13

On 2026-12-12 the owner asked whether the suite holds a lot of idiotic tests, and then ordered: "be
absolutely brutal with the tests. Remove anything and everything that is not absolutely required."
This file records what that did to designer-portal's web specs (`frontend/e2e`): what went, what stayed and
why, and what is left to do. documentation-portal has its own copy for its own specs. Backend and Android tests
were pruned separately and are not counted here. Every deleted test is listed with its reason in
[tests-deleted.md](tests-deleted.md).

## The rule that decided each test

A test stays only if its failure would mean a real user-visible bug, data loss, or a security or
privacy hole that no other remaining test would catch. In practice a test stayed when it guards:

1. security, sign-in, sessions, permissions, roles, privacy, two-step sign-in, or the Aadhaar
   switches being off by default;
2. data integrity: writes, edits, deletes, sync and the offline queue, imports and exports,
   uploads and media keys;
3. a contract between the client and the backend: request and response shapes, shared vector and
   contract files, and the files the two portals keep identical;
4. the trace engine, which was left to its owners in this pass (below);
5. one happy path and the key failure path of a critical journey;
6. a regression for a bug that reached production, once, when nothing else covers it;
7. an owner rule that is checked statically (no comments, naming, banned controls and APIs);
8. an approved design fidelity board.

Everything else went: tests that read source code as text and look for substrings, tests of copy,
CSS classes, colours, layout, animation and icons, tests of trivial helpers and of library
behaviour, exhaustive variants (one to three representative cases stay), the same behaviour tested
at several layers, browser specs that no workflow runs and that are not the only representative of
a journey, and duplicates.

## The numbers

| | Before | After |
| --- | --- | --- |
| Spec files in `frontend/e2e` | 388 | 248 |
| `*-unit.spec.ts` files | 292 | 216 |
| `test(` call sites | 4167 | 1026 |
| Lines of spec code | 75,620 | 26,430 |
| Tests listed by `npx playwright test --list` | 4937 | 1600 |
| Tests in the `npm run test:unit` selection | 3781 | 1144 |
| Spec files that read files from disk | 233 | 77 |
| `waitForTimeout` calls in `frontend/e2e` | 120 | 34 |

Before is the base `ff4bccd8`; after is this branch. "Listed" counts every generated case, so a
loop over three widths counts three times.

Of the spec files that existed at the base, 140 were deleted, 209
were trimmed and 39 were kept whole. Five specs that open no page but lacked the `-unit` suffix, so that no job ever ran them, were renamed into the unit selection: `photo-measure`, `image-quality`, `photo-intake-ranking`, `artisan-card-panel` and `workshop-codes` (now `*-unit.spec.ts`). Their 29 tests pass; one expectation of old wording in `workshop-codes` went.

### What the deleted tests were

- **Source text.** 880 tests read a component, page or library file as a string and
  checked it for a substring or a pattern. They broke on a harmless refactor and passed when the
  behaviour was broken, so they all went, except the static guards listed below.
- **Copy, layout and display.** Wording, class names, colours, spacing, sort order on screen,
  counters, pickers, focus and motion.
- **Variants and duplicates.** Exhaustive loops cut to one to three cases, viewport loops cut where
  the check is not responsive, and the same rule tested at several layers cut to the cheapest test
  that still catches the bug.
- **Browser specs that ran nowhere.** Specs that need a signed-in stack on a laptop and that no
  workflow runs, unless they were the only representative of a journey. Some of them already
  asserted copy the screens no longer show, so they could not have passed.

## Static guards kept, to become one lint rule or script

These read source as text on purpose: each is the only guard of an owner rule, a security or
privacy rule, or the identity of a file shared with the other portal. They stay until each is
turned into an eslint rule or a single script; none of them should grow.

| Spec | Guard, and what it should become |
| --- | --- |
| `aadhaar-unit.spec.ts` | every Aadhaar component returns null while aadhaarEnabled is false (source text, only guard of the default-off flag on screen): convert to a lint/script check |
| `aadhaar-unit.spec.ts` | no Aadhaar copy mentions a method the deployment lacks (owner rule: never ship gap admissions; kept as the one copy of that guard, the oidc, ministry-desk and admin-gap copies were deleted): fold into the no-gap-admission lint rule |
| `ai-verbs-unit.spec.ts` | the sync push refuses to invent a grant (source text over lib/designWorkshopStore.ts): only guard that an unrecognised consent token is never pushed as GRANTED and that only a landed push marks consent synced; convert to a behavioural unit test of the push or a lint script |
| `ai-verbs-unit.spec.ts` | there is no way to write a verb's output into a field (source text over AiVerbReviewDialog/AiVerbSelectionMenu/MediaAiVerbs: no onChange(, clipboard, commit(, execCommand, StoredRichDoc): owner rule that AI verb output is never written into a record field; convert to an eslint no-restricted-syntax rule scoped to those files |
| `artisan-card-panel-unit.spec.ts` | the panel renders the server's QR SVG without dangerouslySetInnerHTML (expect(PANEL).not.toContain): convert to a react/no-danger lint rule scoped to components/artisans |
| `cookie-session-proxy-unit.spec.ts` | no client code stores, reads or sends the session token (no Authorization Bearer in client code, no field_repo_token in localStorage): make a lint rule; the proxy.ts no-body-read regex was stripped, the vercel.json skipMiddlewareRequestBody config check stays |
| `coverage-unit.spec.ts` | the coverage bundle reaches for no tile server and no mapping library: banned-import guard over components/map/coverage and shapeGeometry.ts; convert to an eslint no-restricted-imports rule |
| `craft-no-free-text-unit.spec.ts` | no screen has a free-text craft input (sweep of components/ and app/ for name="craftName"/"newCraftName"): convert to a lint rule or the shared static-guard script |
| `craft-no-free-text-unit.spec.ts` | the shared craft files match the pinned digests both portals carry: cross-portal parity, fold into one parity script |
| `data-explorer-web-imports-unit.spec.ts` | "a shared file imports only what both portals carry" (source scan of the shared tree's imports against shared/data-explorer-web-imports.json): convert to one script with the sync check later |
| `data-explorer-web-imports-unit.spec.ts` | "the manifest describes the files on disk" and "both portals carry the same data explorer" (hash and peer parity of shared/data-explorer-web.sha256): fold into scripts/sync_data_explorer.py --check later |
| `design-workshop-designer-access-unit.spec.ts` | design-workshop-designer-access-unit 'the viewers panel respects admin view; the delete control on this page does not': only guard (design-workshop-viewers.spec.ts deleted) that app/(protected)/design-workshops/page.tsx renders DesignWorkshopViewersPanel only under isAdmin(user) && adminMode and the delete control only under isContentAdmin(user); convert to one AST lint over that page |
| `designer-profile-unit.spec.ts` | designer-profile-unit 'the ceiling the box prints is the ceiling the server applies': reads DesignerProfileForm.tsx and backend/app/schemas/designers.py as text to pin the 300-character address ceiling on both sides; convert to one contract script |
| `field-voices-unit.spec.ts` | "the control is on every page a withdrawal is made from" (FieldVoicesPanel admin gate and its mounts, read as source; only guard, no behavioural test mounts the panel): convert to one script later |
| `form-primitives-rule-unit.spec.ts` | "no plain <select>" and "no native date input": make an eslint no-restricted-syntax rule on JSXOpeningElement[name.name='select'] (allow components/ui/calendar.tsx) and JSXAttribute[name.name='type'][value.value='date'] |
| `model-viewer-unit.spec.ts` | model-viewer-unit 'the bundle was built from the current sources': hash of lib/modelFormats.ts, modelViewerCore.ts, modelViewerAndroidEntry.ts must equal the viewer.js header; make it a check script beside scripts/build-android-model-viewer.mjs |
| `oidc-sign-in-unit.spec.ts` | the OIDC callback route sets Cache-Control no-store and Referrer-Policy no-referrer (only guard that the code never leaks): convert to a lint/script check |
| `questionnaire-web-imports-unit.spec.ts` | the shared-tree import rule; better as one script beside scripts/sync_questionnaire.py |
| `review-aids-unit.spec.ts` | signing out forgets every drafted tray: its AuthProvider.tsx 'clearReviewTrays();' substring is the only guard that sign-out wipes drafted review notes from a shared browser; convert to a behavioural sign-out test or a lint script |
| `scan-parity-unit.spec.ts` | the Android test reads the web's fixture byte for byte / the shared scan files are the other portal's: byte-equality parity checks; fold into the shared-manifest parity script (backend test_shared_parity) and drop the spec |
| `set-password-link-token-unit.spec.ts` | the set-password page scrubs the token from the address (replaceState) before checking the link: only guard of that ordering; convert to a lint/script check |
| `set-password-session-unit.spec.ts` | set-password page calls clearSession() after setPasswordWithLink and before setDone (only guard that a shared browser drops the old session): convert to a lint/script check |
| `sketches-persistence-unit.spec.ts` | sketches-persistence-unit 'a rating that never reached the server is queued...': submitOrQueueDesignRating may queue only a transient non-ApiError and must rethrow a refusal; only guard of that outbox rule, make it a lint/script check or a behavioural unit test |
| `transcript-web-imports-unit.spec.ts` | "a shared file imports only what both portals carry" (source scan of the shared tree's imports against shared/transcript-web-imports.json): convert to one script with the sync check later |
| `transcript-web-imports-unit.spec.ts` | "the manifest describes the files on disk" and "both portals carry the same viewer" (hash and peer parity of shared/transcript-web.sha256): fold into scripts/sync_transcript_web.py --check later |
| `workshop-post-holder-readonly-unit.spec.ts` | file-write hold pair: the sweep 'every web call that changes a stored file comes from one of the held screens above' (restored) pins that only seven known files DELETE /media/{id}, call transcribeMediaNow or decideIdentityPhotograph, and none call /relink; the MEDIA_SCREENS loop (kept by this pass) pins that those seven screens are gated by the post-holder hold; convert both to one call-site lint script |

## Left alone in this pass

- **The trace engine.** `trace-bench-unit.spec.ts`, `trace-colour-unit.spec.ts`, `trace-conformance-unit.spec.ts`, `trace-engine-presets-unit.spec.ts`, `trace-engine-unit.spec.ts`, `trace-exports-unit.spec.ts`, `trace-models-bench-unit.spec.ts`, `trace-models-conformance-unit.spec.ts`, `trace-models-delivery-unit.spec.ts`, `trace-models-runtime-unit.spec.ts`, `trace-noise-unit.spec.ts`, `trace-parity-unit.spec.ts`, `trace-resources-unit.spec.ts` are listed in `shared/trace-engine.sha256` or pin the
  engine's parity and noise behaviour, and the engine's owners are changing them now. They were not
  touched. `trace-bench-unit.spec.ts` alone takes 254 s of the `Unit specs` step;
  see the plan.
- **Production checks.** `frontend/release-gate/` (signed-in dashboard, search reach) is owner
  mandated and untouched.
- **Design fidelity boards.** The `fidelity-*` specs keep their approved boards and widths.

## Questionnaire feature markers

`backend/tests/test_questionnaire_feature_parity.py` needs each feature in
`shared/questionnaire-features.json` to carry an `@qf:<ID>` marker on a test. The owner relaxed it
during this pass to one tagged test on any client. The web specs of the two portals together still
carry all 112 features, so no feature depends on the Android tests. Where both portals
carried the same marker on a copy of the same shared code, the copy in documentation-portal went.

## Specs that run against a local stack

`Browser specs against a local stack` in `.github/workflows/checks.yml` runs these in the full tier.
It brings up a Postgres service, the API with `scripts/seed_test_accounts.py`'s accounts, a MinIO
bucket, two artisans sharing a craft, a design workshop and a one-question questionnaire workbook,
then builds the web against that API. Before 2026-12-13 no job ran them:

- `back-control` (a dirty record form asks before Back discards it);
- `carry-context` (the privacy test only);
- `cookie-session-smoke`;
- `design-workshop-create-adopt-race`, `design-workshop-draft-owner`, `design-workshop-stage-integrity`
  (the design workshop create and edit journeys, and a second account on one browser);
- `inline-create-hydration` (the only browser happy path for creating a record);
- `location-offline-state` (a required State stays answerable offline);
- `outbox-schema-skew-drain`;
- `report-download` (report export);
- `workshop-codes-ui` (the QR scanner stops the camera on the way out);
- `access-refusal-unit`, which drives a browser and is excluded from `npm run test:unit` by name
  (the sign-in failure path).

The first run found rot, fixed in the specs, never in the app:

- the sign-in form and the workshop title picker changed;
- designers no longer create design workshops;
- crafts need a sub-category and a GI status;
- the stage and workshop-code messages were reworded.

`workshop-codes-ui`'s empty-roster test was deleted. It only asserted a sentence the page no longer
shows, and never exercised the roster entry its title names.

`location-mandatory` and `location-legacy-and-theme` were deleted rather than kept because their
remaining tests asserted copy the form no longer shows. The rule that a new record needs a coordinate
now has no web test; a unit test of the form's save gate should replace them.

## CI time

Measured on the last green `Checks` run before this pass (run 49003353994, 2026-12-12): the `Unit specs` step of
"Web typecheck, lint and unit specs" took 385 s for 3773 tests on one
worker. Matching that log test by test against what is left:

- the tests this pass removed took about 24 s of it;
- the tests that stay take about 361 s, of which the trace engine's specs take
  309 s (254 s in `trace-bench-unit` alone);
- so the unit step goes from about 385 s to about 361 s. The unit tests
  were cheap one by one; the step is the trace bench.

The browser jobs lose far more. Estimated from the share of listed tests that went, against the
"Run the spec" step of the same run:

| Job | Step before | Tests listed before → after | Estimated saving |
| --- | --- | --- | --- |
| Data explorer in a browser | 240 s | 152 → 12 | about 221 s |
| Back to the list in a browser (list-back-nav, page-width, record-edit-refusal) | 153 s | 94 → 39 | about 90 s |
| Transcript viewer in a browser | 85 s | 62 → 8 | about 74 s |
| Questionnaire screens in a browser | 84 s | 74 → 40 | about 39 s |

That is about 7.5 minutes of runner time per `Checks` run. Wall-clock time moves
less, because the jobs run side by side and the longest web job is the unit step, which the trace
bench holds up.

## Other findings

- **Sleeps.** `waitForTimeout` calls fell from 120 to 34; the rest are
  in the fidelity specs (waiting for fonts and motion to settle before a screenshot) and in the
  few signed-in browser specs that remain.
- **A spec that starts its own browser.** `fidelity-build-learned-models.spec.ts` launches its own
  Chromium instead of using the Playwright fixture; it is a fidelity board, so it stays, but it
  should move to the fixture.
- **Slowest unit test.** In `data-explorer-engine-unit.spec.ts`, "a large file that drops resumes
  with a Range request and lands whole" takes about 21 s of the file's 23 s, comparing a 20 MB
  `Uint8Array` with `toEqual` element by element. A byte comparison as strict (`Buffer.compare`)
  would take under a second. Locally it failed twice in three runs with `write UNKNOWN` and passed
  on the third; the base version also passed locally, so this is the test's memory load, not this pass.
- **One worker.** `playwright.config.ts` runs one worker unless `E2E_WORKERS` is set, and the
  `Unit specs` step does not set it. The unit specs share no state, so four workers would cut the
  non-trace part of the step to about a quarter.
- **Most loaded browser specs.** `fidelity-build-web` (18 `page.goto`), `fidelity-build-errors`
  (14), then the questionnaire journey specs. Failing-first proofs are a backend job and are not
  in this pass.

## Coverage given up that rules 1 to 3 might still want

These went because nothing ran them, or because the server enforces the same rule, but they touch
security, privacy or data integrity. The owner decides whether each needs a new test:

- **`/settings/api-keys` for a Professor.** The only check that the page refuses a Professor was a
  browser spec no workflow ran (`provider-order`). The route guard (`isAdmin`) has no unit test; the
  server's `require_admin` still refuses. A one-line `canAccessRoute` test would cover it.
- **A refused consent stops AI work.** `consent-opt-out-unit` went; the server refuses AI work on a
  refused consent and its backend tests cover that.
- **Photo intake.** Not filing a photo twice, the re-pick race when a trace is attached, and never
  pointing a photo at the cover photograph were checked only by browser harnesses no workflow ran.
- **The upload quality gate's refusals.** Only its "never refuses a good photo" tests remain.
- **Trace option names.** The panel's option table was checked against the engine's sanitiser; a
  misspelt option would now pass silently.
- **Same password on first sign-in.** Refusing a new password equal to the current one is checked
  only by the server (`auth.py`).
- **Sharing re-grant.** "Retrying does not re-grant the three that succeeded" was in a browser spec
  no workflow ran; it relies on the grant endpoint being idempotent.
- **`/workshop-access/manage` for a non-admin.** The client redirect lost its only check; the server
  refuses every viewer route to non-admins.
- **A new record needs a coordinate.** The browser specs that checked it asserted old copy and
  went; it needs a unit test of the form's save gate.
- **Role labels.** `role-ladder-parity-unit` compared role labels and order with the backend; the
  backend parity test still pins keys and ranks, and labels are copy.

## For the release owner

- `.github/workflows/checks.yml` still names deleted specs: `data-explorer-sort`, `data-explorer-filters` and
  `data-explorer-ticks` in the data explorer job (line 439), and `questionnaire-bottom-actions` in the
  questionnaire job (line 491). Playwright ignores a named file that does not exist when another
  file in the same command matches, so neither job fails, but the lines should go.
- `backend/tests/test_role_ladder_parity.py` names `role-ladder-parity-unit.spec.ts` in an
  `enforced_by` string, and `backend/tests/test_reference_carry.py` names
  `cascade-process-product-unit.spec.ts` in an assertion message. Both specs are deleted; the
  backend tests do not read them.
- `android/app/src/test/java/com/designprototype/workshop/data/DwQrEncodeTest.kt` cites
  `frontend/e2e/workshop-codes.spec.ts`, now `workshop-codes-unit.spec.ts`.
- `frontend/components/designworkshop/report/ReportSheet.tsx` has a comment naming
  `report-page-label-unit.spec.ts`, which is deleted.
- Docs that cited a deleted spec by path now name it as removed on 2026-12-13. Prose that describes
  what a deleted spec checked, and the archive docs, still read as before.
- Land both portals' `quality/tests` together: documentation-portal no longer carries the
  `@qf` markers that designer-portal's specs carry, and the shared data explorer, transcript and
  field voices specs are byte-identical across the two.
- The `shared/*.sha256` manifests are generated. If one conflicts on merge, re-run the sync script
  that owns it (`scripts/sync_data_explorer.py`, `sync_transcript_web.py`, `sync_field_voices.py`)
  with `--to` the other portal rather than editing the file.
- Every unit spec that is left, except the trace engine's, passed locally after the last merge.
  The trimmed browser specs were checked by `tsc`, eslint and `playwright test --list` only; their
  first run is CI.
- `docs/REPO_FACTS.md` needs regenerating after the merge.

## Plan, in order

1. Move `trace-bench-unit.spec.ts` out of `npm run test:unit` into its own job or the bench
   workflow (with the trace engine's owners). That is 254 s off the longest web job.
2. Set `E2E_WORKERS=4` on the `Unit specs` step, and replace the 20 MB `toEqual` in
   `data-explorer-engine-unit` with a byte comparison.
3. Turn the static guards above into eslint rules or one script, then delete their specs.
4. Decide the browser specs that no job runs (listed above): give each a CI job or delete it.
5. Fix the workflow lines and other references listed for the release owner.

## Every spec, with its verdict

"Kept under rule" names the numbered reasons above. Files from the first, mechanical pass that
removed only source-text tests say how many went; the second pass's reason follows.

| Spec | Action | Test call sites | Kept under rule | Why |
| --- | --- | --- | --- | --- |
| `a11y-barriers.spec.ts` | deleted | 8 → 0 | - | non-CI browser spec (needs E2E_EMAIL and a local stack): screen-reader announcements, contrast and focus; not the representative of any critical journey |
| `aadhaar-unit.spec.ts` | trimmed | 10 → 5 | 1,7 | 1 source-text tests removed; kept the three flag-parser tests, the guard that every Aadhaar component draws nothing while the switches are off (Aadhaar default off), and the one no-gap-admission copy guard; dropped the consent-tick source text (server returns consent_required), consent copy, QR heuristic and label maps |
| `access-refusal-unit.spec.ts` | trimmed | 4 → 2 | 5 | sole representative of the sign-in failure path: kept wrong password and awaiting-approval (the shipped confusion); dropped the suspended and no-label variants |
| `account-recovery-unit.spec.ts` | trimmed | 13 → 3 | 1,3 | 2 source-text tests removed; kept sign-out-everywhere/password-link offers (provisioner only), the new-account request body and the two-step header read; dropped source-text, copy, formatter and duplicate tests |
| `action-group-unit.spec.ts` | deleted | 7 → 0 | - | CSS class strings of the button-row layout and source-text wiring checks; layout only |
| `admin-gap-features-unit.spec.ts` | trimmed | 5 → 1 | 1 | 1 source-text tests removed; kept the annual-plan read/run gate over every tier and the route guard |
| `admin-serve-as-unit.spec.ts` | trimmed | 19 → 3 | 1 | kept the post holder sets with the assign gate, the posts a tier may hold, and the Workshops I monitor read/route gate over every tier |
| `ai-layers-unit.spec.ts` | deleted | 17 → 0 | - | AI layer tree grouping, provenance labels, tier wording and error sentences are display and copy; the server keeps every layer and refuses bad writes |
| `ai-verbs-unit.spec.ts` | trimmed | 20 → 8 | 1,2,3,6,7 | 2 source-text tests removed; kept the verb request bodies and the 201 shape (3), the offline consent merge and its fail-closed case (1,2), the shipped device-only-workshop refusal (6) and two source guards (consent push, no write of verb output); dropped layer-tree display, labels, client-side pre-checks the server repeats, and source-text checks |
| `api-error-text-unit.spec.ts` | trimmed | 8 → 3 | 3 | kept the error-envelope contract: top-level message of the new envelope, string and coded-object detail, and per-field error mapping in both server shapes |
| `artisan-card-panel-unit.spec.ts` | trimmed | 5 → 2 | 1,3 | kept the single-card PDF route shape (request contract, source-text expects stripped) and the QR-as-image plus Aadhaar mask test (privacy, XSS ban) |
| `artisan-card-unit.spec.ts` | trimmed | 5 → 3 | 3 | kept the three shared-vector contract tests (check and short code, parse, signed payload parse) |
| `artisan-form-contract-unit.spec.ts` | kept | 3 → 3 | 3 | shared artisan form contract (body key, missing-dates refusal vectors, months 0..11); must stay byte-identical with FR (backend test_artisan_form_contract compares it); left untouched |
| `back-control.spec.ts` | trimmed | 3 → 1 | 2 | non-CI, but the only behavioural test that a dirty record form prompts before Back discards it (data loss in a form); kept that test, loop cut from five form pages to two (New artisan, Workshops) |
| `badges-unit.spec.ts` | kept | 8 → 8 | 1,3 | module-level mutable state (let owners, shared badge store) makes the file all-or-nothing; it carries the account-switch privacy test (another account's badges never shown) and the shared badges-contract.json key check |
| `batch-result-sweep-unit.spec.ts` | deleted | 6 → 0 | - | 3 source-text tests removed; the call-site sweep went in the mechanical pass; what remained was the sweep's own self-test, a BatchResult literal checked against itself, and the MediaBatchError constructor |
| `browse-page-turn-unit.spec.ts` | deleted | 5 → 0 | - | all five read BrowseByType/DataExplorer source as text; the browse journey is covered by the CI data-explorer specs |
| `bulk-pick-all-unit.spec.ts` | trimmed | 6 → 1 | 2 | kept remainingOptions (an All press never adds a row twice); dropped label/copy tests, source-text wiring checks and the Android copy comparison |
| `capped-lists-unit.spec.ts` | trimmed | 24 → 3 | 2,6 | kept the three craft-change rules that decide which linked artisans a record form drops (an off-page artisan was being dropped); everything else was notice copy or source text |
| `carry-context.spec.ts` | trimmed | 6 → 1 | 1 | kept only the privacy check: the carried context stores no identity number and is never served to another account (the only test of lib/carryContext) |
| `cascade-process-product-unit.spec.ts` | deleted | 8 → 0 | - | 3 source-text tests removed; checks the Android-bundled registry dump and the web hydration table; backend test_reference_registry pins the registry and test_the_web_carries_the_same_hydration_table pins the web table |
| `change-password-card-unit.spec.ts` | trimmed | 13 → 3 | 1 | kept hasOwnPassword/canSetFirstPassword and providerConfirmationRequired (fresh provider sign-in before a first password), source expects stripped |
| `clean-photo-unit.spec.ts` | trimmed | 9 → 2 | 2,3 | the cleaned copy's upload body (derivedFromId, provenance, name and type) and where a learned model record sits in the derivation stay; offer gates, labels, list order and source-text bundle checks go |
| `consent-opt-out-unit.spec.ts` | deleted | 3 → 0 | - | a one-line equality (consentRefused) plus switch copy and source text; the server refuses AI work on a refused consent and backend tests cover it |
| `content-admin-unit.spec.ts` | trimmed | 11 → 2 | 1 | kept the content-admin set and isContentAdmin per tier and the questionnaire delete gate; stripped the source-text expects from the delete-gate test |
| `cookie-session-proxy-rewrite-unit.spec.ts` | trimmed | 4 → 3 | 1 | kept the middleware rewrite (cookie to bearer, Vercel headers stripped), its cross-site 403 and the session-route pass-through |
| `cookie-session-proxy-unit.spec.ts` | trimmed | 19 → 14 | 1 | kept sign-in cookie, two-step pass-through, CSRF refusals and pass, rotation, sign-out, end, adopt, legacy-token migration, viewer address, bearer rules, header allowlist and the token-storage ban |
| `cookie-session-smoke.spec.ts` | trimmed | 2 → 1 | 1,5 | kept the only form sign-in to sign-out journey with HttpOnly cookie, CSRF and storage checks (sign-in happy path) |
| `cost-integrity-port-unit.spec.ts` | trimmed | 4 → 2 | 3 | kept the shared cost case table run against the backend golden output and the U+0085/U+FEFF label edge (labels and cautions are part of the compared payload; the edge is not in the table); dropped the fixture sanity check and an unsynced-count helper |
| `coverage-map-unit.spec.ts` | deleted | 7 → 0 | - | SVG markup, fill classes, hatch paths and label positions of the coverage map: CSS and layout; the fills themselves are checked by coverage-parity-unit |
| `coverage-parity-unit.spec.ts` | trimmed | 3 → 2 | 3 | kept the shared quantile and fill tables Android also runs; dropped the Android-copy byte check that backend test_shared_map_files::test_the_web_and_android_read_one_parity_fixture already makes |
| `coverage-unit.spec.ts` | trimmed | 13 → 1 | 7 | 1 source-text tests removed; kept only the no-tile-server / no-mapping-library guard (docs/COVERAGE_MAP.md rule, no third-party request); dropped geometry decoding, bin labels, FY labels, URL state and marker clustering (rendering; bins and fills are covered by coverage-parity-unit) |
| `craft-add-draft-unit.spec.ts` | trimmed | 9 → 1 | 2 | 3 source-text tests removed; kept the review-edit craft being read-only (no typed craft through review edit; source-text expect stripped) |
| `craft-catalogue-unit.spec.ts` | trimmed | 7 → 3 | 2,3,5 | kept craft search (folding and ranking; a craft must be found to create a record), free-text resolution to exactly one craft, and refusal of a malformed catalogue body |
| `craft-codes-unit.spec.ts` | deleted | 3 → 0 | - | option labels, heading copy and source text; the server gates /craft-codes/unmapped |
| `craft-no-free-text-unit.spec.ts` | trimmed | 8 → 2 | 2,3,7 | 4 source-text tests removed; restored the free-text craft sweep (removed by the mechanical pass; only guard that crafts are always picked from the catalogue) and kept the pinned-digest parity of the shared craft files; dropped the import allow-list and the sibling byte-compare |
| `craft-picker-empty-unit.spec.ts` | deleted | 3 → 0 | - | 2 source-text tests removed; a failure notice's wording |
| `craft-return-path-unit.spec.ts` | kept | 3 → 3 | 1 | the only guard of the open redirect on the crafts return parameter (protocol-relative, control characters, backslashes) plus ordinary paths still returning |
| `cross-portal-lookup-unit.spec.ts` | trimmed | 7 → 3 | 1,2 | kept: a match prefill never carries an Aadhaar number, a typed Pehchan number survives a match without one, and the consent tick names every shared field (source reads stripped) |
| `custom-questionnaire.spec.ts` | deleted | 2 → 0 | - | needs a live stack and runs in no workflow; the retire-not-delete rule is pinned by custom-sections-unit and the form journey by questionnaire-dr-web |
| `custom-sections-unit.spec.ts` | trimmed | 51 → 22 | 2,3 | kept the PUT body contract (keys, types, bounds read from the Python service, field order), retired fields and sections never dropped or revived, the _custom merge rules, and retire-not-delete for answered questions; client-side copies of server validation, readiness counters, search index and authoring hints went |
| `dashboard-megacard-unit.spec.ts` | deleted | 32 → 0 | - | 28 source-text tests removed; all source text: colour ramps, storage wrapping, card counts and grid layout of the dashboard mega cards |
| `dashboard-tile-parity-unit.spec.ts` | trimmed | 8 → 1 | 1 | kept the per-tier matrix (tile predicate, nav row and URL guard agree) for the two pinned destinations; ROLES and OFFERED declarations unchanged for backend test_role_ladder_parity; stripped its source-parsed tile expects |
| `data-explorer-engine-unit.spec.ts` | trimmed | 27 → 18 | 1,2,3 | export integrity of the zip/folder engine: byte-exact archives, BOM, zip64, failed list, Range resume, no half files, streaming, conversion names (only carrier of @qf:X11), cancel, folder resume, memory limit, unique names, the selection request body, one fetch per file, pause/resume (KEEP 2, 3), and cached tables keyed per viewer (KEEP 1) |
| `data-explorer-filters-unit.spec.ts` | trimmed | 13 → 2 | 3 | filter params, facet order and values against the shared contract, and the CSV query the server receives (KEEP 3); copy, layout widths, text-body parsing and picker logic went |
| `data-explorer-filters.spec.ts` | deleted | 13 → 0 | - | filter pickers, empty states, Bengali column widths, pane overlap and saved-view filters at three widths: UI behaviour; the filter params contract and CSV query stay in data-explorer-filters-unit (@qf:X13 still carried there and in data-explorer-redesign-unit) |
| `data-explorer-preview-unit.spec.ts` | trimmed | 24 → 1 | 6 | one regression: transcript counts read as loading, never 0, and a cut list says so (shipped bug, fixed in 0.0.15; its browser twin in data-explorer.spec is deleted); clocks, find, waveform, speakers, shortcuts and formatters went |
| `data-explorer-redesign-unit.spec.ts` | trimmed | 30 → 7 | 2,3,6 | a 200 that is not a workbook is never saved, report/file Range resume (KEEP 2), report options as query params and the extras untick (KEEP 3), the in-flight address regression (KEEP 6), and the only carriers of @qf:X14 and X16 |
| `data-explorer-sort-unit.spec.ts` | trimmed | 8 → 2 | 3 | sort keys, labels, directions and per-route defaults against the shared contract, and the sort param the server receives (default never sent) (KEEP 3); parsing, menu order, remembered choice and the fake's own order went |
| `data-explorer-sort.spec.ts` | deleted | 4 → 0 | - | server sort order, long-name truncation and sort panel placement at three widths: UI ordering and layout; the sort contract stays in data-explorer-sort-unit |
| `data-explorer-ticks.spec.ts` | deleted | 4 → 0 | - | tick-mark shape screenshots (lucide Check, no font glyph) at two widths: visual constants, not KEEP 1-8 |
| `data-explorer-web-contract-unit.spec.ts` | trimmed | 4 → 2 | 3 | the e2e fakes match the shared overview schema and browse sends the server's type tokens (KEEP 3); the checker self-test and count wording went |
| `data-explorer-web-imports-unit.spec.ts` | trimmed | 6 → 4 | 3 | import rule, module list, manifest and peer parity of the byte-identical shared data explorer tree (KEEP 3); file-list and service-worker substring checks went |
| `data-explorer.spec.ts` | trimmed | 83 → 12 | 1,2,5,6 | folder zip with its failed file, single-file failure and retry, transcript zip export, report export happy and failure path, share link made and turned off, search reaching the last record, the typed-search regression, and the only carriers of @qf:X4 X5 X6 X7 X8 X9 X12; layout, theme, keyboard, preview, tables, filters, saved views, pause and navigation tests went |
| `data-go-links-unit.spec.ts` | trimmed | 3 → 2 | 1 | route gating of /data/go and /data (KEEP 1) and the open-redirect guard safeInternalHref (KEEP 1); the 403/404 panel wording went |
| `data-search-panel-unit.spec.ts` | deleted | 11 → 0 | - | search panel helpers (clock, labels, paging labels, URL state, sort keys) are UI; the search journey incl. paging, Show all and the legacy fallback is covered by CI data-explorer.spec.ts 'search reaches every record' and release-gate search-reach |
| `date-bound-refusal-unit.spec.ts` | trimmed | 12 → 1 | 2 | kept the parse test (an impossible date such as 31/02 is refused, never rolled into March); the other eleven drove a spec-local DateBox copy of the component, not production code |
| `date-picker-float.spec.ts` | deleted | 13 → 0 | - | non-CI browser spec: calendar popover placement, keyboard, theming and motion |
| `deferred-tools-unit.spec.ts` | deleted | 4 → 0 | - | source-text checks of next/dynamic replacement and failure copy |
| `deleted-workshops-unit.spec.ts` | deleted | 21 → 0 | - | 8 source-text tests removed; copy of the trash card's notices and labels plus one source-text mount check; no permission, write or contract |
| `derived-fields-unit.spec.ts` | trimmed | 5 → 1 | 3 | 1 source-text tests removed; kept the server golden (45 cases, web derivation equals what the save writes) |
| `design-workshop-adopt-scope-unit.spec.ts` | deleted | 13 → 0 | - | 9 source-text tests removed; source-text checks of the adopt dialog and page copy plus a RENDER_CAP constant |
| `design-workshop-approvals-unit.spec.ts` | trimmed | 13 → 9 | 1,5 | admin-approve gate: which decisions are offered per status, the rule-7 and absent-mayDecide refusals fail closed, the export pinned on hand-on, and the route guard; dropped decision-kind/sign-off copy and a legacy reviseKind fallback |
| `design-workshop-create-adopt-race.spec.ts` | trimmed | 2 → 1 | 2,5 | non-CI, but the only browser path of the design workshop create journey and its key failure: a create whose answer is lost is resumed and adopted, never sent twice (resolveInterruptedCreate has no unit test) |
| `design-workshop-create-gate-unit.spec.ts` | trimmed | 20 → 12 | 1,2 | create gate per role (ALL_ROLES kept for test_role_ladder_parity), the offline mint gate, the decline rule for may-create accounts, and adoption keeping typed data and never sweeping rows |
| `design-workshop-create-idempotence-unit.spec.ts` | trimmed | 8 → 5 | 2 | offline and transient-failure creates keep the draft and stamp createSentAt only when the POST went out; a refusal writes no draft; the whole header (workshop link) reaches the draft |
| `design-workshop-designer-access-unit.spec.ts` | trimmed | 5 → 2 | 1,7 | viewer administration is admin-only for all 11 tiers (the names test_role_ladder_parity requires), plus the one source guard that the viewers panel and the delete control sit behind their permission checks |
| `design-workshop-designer-removal-unit.spec.ts` | deleted | 13 → 0 | - | every test read source as text |
| `design-workshop-designer-team-unit.spec.ts` | trimmed | 23 → 7 | 2,3 | 4 source-text tests removed; the create body's designer keys (none, singular, both with lead first), three representative team normalisations, and an offline create keeping the picked designers |
| `design-workshop-draft-owner.spec.ts` | kept | 1 → 1 | 1,2 | non-CI, but the only check that a second account on the same browser neither sends nor deletes another designer's unsent workshop under its own name |
| `design-workshop-header-diff-unit.spec.ts` | trimmed | 13 → 5 | 2,3 | 1 source-text tests removed; the header PATCH sends only changed keys: untouched sends nothing, one edit sends one key, clearing is sent, NULL equals empty, and status and refused columns are never sendable |
| `design-workshop-inspections-unit.spec.ts` | trimmed | 24 → 8 | 1,3 | the inspection surface gate per tier (ROLES kept for test_role_ladder_parity) and on nested paths, readOnly failing closed on every destination, and the inspector cap, search length and tier set read from the backend |
| `design-workshop-link-picker-unit.spec.ts` | deleted | 21 → 0 | - | 4 source-text tests removed; notice copy and option drawing of the linked-workshop picker; the PATCH only sends changed keys (header-diff kept), so a drawn-blank link loses no data |
| `design-workshop-offline-create-link.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec; the workshop link surviving an offline create is pinned by create-idempotence-unit 'the WHOLE header reaches the local draft' |
| `design-workshop-offline-start-unit.spec.ts` | trimmed | 12 → 9 | 1 | 1 source-text tests removed; the offline create gate: may-create, designer online refused, designer offline link-later, non-runners and signed-out refused, and a designer's draft never posted |
| `design-workshop-phantom-deletion-unit.spec.ts` | trimmed | 10 → 7 | 2 | a row added and binned locally is not a server deletion (the regression), real deletions are recorded, the fold hands office rows back when none was recorded, and the held set only grows |
| `design-workshop-removed-from-unit.spec.ts` | trimmed | 6 → 3 | 2 | a push clears the flags, a deletion made in flight keeps its flag, and a same-millisecond deletion is not lost |
| `design-workshop-report-history.spec.ts` | deleted | 3 → 0 | - | non-CI serial browser spec of report history/diff screens; not the export journey (report-download.spec.ts represents report export) |
| `design-workshop-report-preview-race.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec of a preview-selection race; UI only |
| `design-workshop-schema-skew.spec.ts` | deleted | 2 → 0 | - | non-CI browser spec; schema-refusal triage and its clearing on the next run are unit-tested in schema-refusal-unit and draft-store-drift-unit |
| `design-workshop-search-filters-unit.spec.ts` | trimmed | 15 → 4 | 1,3 | who may view and who may export design-workshop data per tier (EVERY_ROLE kept for test_role_ladder_parity), and the filters and type bucket reaching /search/unified |
| `design-workshop-search-unit.spec.ts` | trimmed | 24 → 3 | 5 | in-workshop search journey: an Odia query finds its field, an empty query shows nothing, and a hit links to its stage, field and row |
| `design-workshop-search.spec.ts` | deleted | 2 → 0 | - | non-CI browser spec; in-workshop search is kept in design-workshop-search-unit and the search journey runs in CI via data-explorer specs |
| `design-workshop-server-refusal.spec.ts` | deleted | 2 → 0 | - | non-CI browser spec; a 5xx named as a refusal is kept in design-workshop-stage-integrity and draft-store-drift-unit |
| `design-workshop-stage-integrity.spec.ts` | trimmed | 4 → 3 | 2,5 | non-CI, but the only browser path of the design workshop stage edit journey: save happy path, a 500 named as a refusal, and opening a stage on a slow link erasing nothing |
| `design-workshop-stale-rows.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec; an emptied collection not folded back is unit-tested in stage-fold-unit |
| `design-workshop-status-surface-unit.spec.ts` | trimmed | 12 → 2 | 1,2 | 9 source-text tests removed; approved and handed-on reports are frozen and take no header edit; a legacy SUBMITTED row keeps its way back |
| `design-workshop-viewers-search.spec.ts` | deleted | 4 → 0 | - | non-CI browser spec (module-level state, all or nothing) of the viewer picker's search and debounce; UI only |
| `design-workshop-viewers.spec.ts` | deleted | 7 → 0 | - | non-CI mocked browser spec (module-level state, all or nothing); viewer routes are admin-only on the server; the client gate is kept as one LINT guard in design-workshop-designer-access-unit |
| `designer-prefill-unit.spec.ts` | trimmed | 9 → 1 | 2 | 1 source-text tests removed; a profile prefill never overwrites what was typed into a stage, and blank boxes still fill |
| `designer-profile-unit.spec.ts` | trimmed | 22 → 4 | 1,3 | the Data tile per tier (ROLES kept for test_role_ladder_parity), /data gated by the dataset-downloader guard while /search stays open, and the required profile columns and address ceiling read from the backend schema |
| `dimension-units-unit.spec.ts` | trimmed | 13 → 4 | 2 | 5 source-text tests removed; kept the conversion table cut to 3 representative rows, refusal of non-numbers, the Decimal(10,2) ceiling and propagate (an emptied box clears its partner so no stale value is saved) |
| `directorate-tiers-unit.spec.ts` | trimmed | 8 → 7 | 1 | kept every directorate-tier permission test (admin refusal, design-workshop sets, stage data, professor floors, minting ceiling, provisioning set, edit-others); ALL_ROLES unchanged for backend test_role_ladder_parity; stripped source-text expects from the edit-others test |
| `discard-keeps-nothing-unit.spec.ts` | deleted | 2 → 0 | - | every test read source as text |
| `discarded-work-unit.spec.ts` | trimmed | 13 → 3 | 2 | 5 source-text tests removed; kept hasUnsavedWork (a partly failed save is not unsaved work, an unsaved edit is) and the date-bound check plus its refusal sentence, which the ui area relies on (date-bound-refusal-unit was cut to rely on them); the five leave-guard wiring tests read source text and back-control.spec.ts drives the guard |
| `draft-banner-editing-unit.spec.ts` | deleted | 5 → 0 | - | which banner rows show on which screen; display only |
| `draft-drain-credential-expiry-unit.spec.ts` | trimmed | 8 → 1 | 2 | 1 source-text tests removed; kept that a plain or wrapped 401 on a stage is handed to the pass and never recorded against the stage |
| `draft-store-drift-unit.spec.ts` | trimmed | 26 → 13 | 2,3 | kept the draft's data paths: undeclared server keys carried through the fold and back up the wire (typed values win, reserved keys never collected), the first push after a create merges and drops the pending sweep without touching typed work, transient and 5xx stage refusals classified (design-workshop pass rely on the 500 case), 415/429 media refusals, the skew refusal clearing on the next run (relied on by the deleted design-workshop-schema-skew spec) and the fold's deletion warning reaching the banner |
| `drag-autoscroll-unit.spec.ts` | deleted | 14 → 0 | - | drag target geometry and edge-scroll speed: interaction feel, not data; the row order itself is guarded by drag-reorder-unit |
| `drag-reorder-unit.spec.ts` | trimmed | 6 → 2 | 2 | kept the all-pairs move (lands where dropped, never loses or duplicates a row) and the same-objects test (a copy would drop unsaved edits) |
| `dropdown-option-labels.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec: option label wording |
| `dropdown-sweep-unit.spec.ts` | trimmed | 71 → 2 | 2 | kept groupRows' index contract (the highlighted row is the one selected) and off-page recovery (a record's own workshop stays selectable and a binned one is never offered) |
| `duplicates-form-unit.spec.ts` | trimmed | 6 → 2 | 3 | 1 source-text tests removed; kept duplicateAcknowledged body shape ([] and the cap of 20) and reading the server's 409 hold and merged-redirect codes |
| `edge-sign-in-redirect-unit.spec.ts` | trimmed | 5 → 3 | 1 | kept matcher covers every protected segment, the signed-out redirect with its way back, and any session cookie passing (a broken pass locks signed-in users out) |
| `error-boundaries-unit.spec.ts` | trimmed | 10 → 1 | 1 | kept the only open-redirect guard (safeNext/signInHref refuse off-site and script targets); the rest was boundary-file source text, error-screen mapping and copy |
| `existing-media-count-unit.spec.ts` | deleted | 3 → 0 | - | 2 source-text tests removed; its one test read component source as text |
| `failure-triage-unit.spec.ts` | trimmed | 23 → 7 | 2,3 | 3 source-text tests removed; kept the failure table the drains obey: every failure to one row bare and wrapped, each predicate equal to its row, nothing both marked and auto-retried, 401 kept out of isTransient, the 0-byte file as permanent, and an unconfigured API keeping queued work |
| `feature-entry-points.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec of dashboard tiles and nav links to /map and questionnaire coverage: navigation, not a critical journey |
| `fidelity-boards.spec.ts` | kept | 1 → 1 | 8 | renders every approved board in docs/design-fidelity/boards/canvas.json at its own size (owner-mandated design fidelity); one loop, no duplicates |
| `fidelity-build-clean-photo.spec.ts` | kept | 1 → 1 | 8 | design fidelity board screenshots (owner-mandated) |
| `fidelity-build-errors.spec.ts` | kept | 11 → 11 | 8,1,5 | design fidelity board screenshots plus the error-page behaviour (401 ends the session and returns to the record, 503 retry, offline reload) |
| `fidelity-build-learned-models.spec.ts` | kept | 2 → 2 | 8 | design fidelity board screenshots (owner-mandated) |
| `fidelity-build-trace-scale.spec.ts` | kept | 1 → 1 | 8 | design fidelity board screenshots (owner-mandated) |
| `fidelity-build-web.spec.ts` | kept | 17 → 17 | 8 | impl captures of the approved data explorer boards at their widths in light and dark; each test writes a distinct board/variant file, none duplicated |
| `fidelity-build.spec.ts` | kept | 1 → 1 | 8 | impl captures for WebAudio, AndroidAudio, AndroidAudioPlayer, WebPreview, AndroidPreview boards; every scene writes a distinct board/variant file |
| `fidelity-interview.spec.ts` | kept | 1 → 1 | 8 | design fidelity board screenshots (owner-mandated) |
| `fidelity-pairs.spec.ts` | kept | 1 → 1 | 8 | pairs every impl capture with its approved board.png for review |
| `field-provenance-unit.spec.ts` | deleted | 9 → 0 | - | the attribution line's wording under a stage field |
| `field-voices-unit.spec.ts` | trimmed | 6 → 4 | 1,3 | 1 source-text tests removed; consent withdrawal bases, subject mapping, path and body to the withdrawal route (KEEP 1, 3), and the restored guard that every withdrawal page mounts the admin-gated control (KEEP 1); status line and string length checks went |
| `first-login-password-unit.spec.ts` | trimmed | 34 → 1 | 1 | 5 source-text tests removed; kept the client-only confirmation-mismatch check (a typo would otherwise become the new password); stripped its source-text expects |
| `form-primitives-rule-unit.spec.ts` | trimmed | 5 → 2 | 7 | kept the two banned-control guards (no native select, no native date input) over app/ and components/ |
| `gated-session-watchers-unit.spec.ts` | trimmed | 13 → 3 | 2 | 6 source-text tests removed; kept the outbox not marking work failed while gated, the mid-sweep gate keeping every staged key and the token, and a gated stage refusal staying pass-level |
| `google-identity-intent-unit.spec.ts` | deleted | 4 → 0 | - | timing of when Google's script loads (intent or idle): load performance, not security; google-signin-devices (CI) proves the button renders and opens Google's window |
| `google-signin-devices.spec.ts` | kept | 1 → 1 | 5 | the CI-run Google sign-in journey (google-signin-devices.yml) |
| `grid-measurement-proposal-unit.spec.ts` | trimmed | 12 → 3 | 2 | 5 source-text tests removed; nothing is written without acceptance, a half reading writes only its dimension, and the written value is two decimals; status sentences and the Android copy comparison go |
| `guide-tracks-page.spec.ts` | deleted | 4 → 0 | - | non-CI browser spec (needs a live stack, module state) about which walkthrough deck a tier sees; walkthrough content is not a security surface and not a critical journey; per-tier scope stays in guide-tracks-unit |
| `guide-tracks-unit.spec.ts` | trimmed | 23 → 1 | 1 | kept the one test that walks ALL_ROLES (deck scope per tier, owner ruling 2026-09-16) so backend test_role_ladder_parity keeps its live user of ALL_ROLES |
| `guide-walkthrough-unit.spec.ts` | deleted | 5 → 0 | - | 1 source-text tests removed; walkthrough step order, anchors, routes and wording: content, not security or data |
| `identity-card-web-unit.spec.ts` | trimmed | 8 → 5 | 1,3 | kept the identity-number guards (a VID never yields an Aadhaar, other card numbers refused, browser rule equals the server rule, only the confirm panel prints a number, the photo is re-encoded before it leaves); parsing variants and a counter went |
| `identity-ocr-unit.spec.ts` | trimmed | 7 → 2 | 1,6 | kept the checksum refusal and the shipped regression where the reader missed the candidate; offer details went |
| `identity-photo-retention-unit.spec.ts` | trimmed | 8 → 3 | 1,3 | 1 source-text tests removed; kept the DISCARD default and its server word, the retention route path matching the server (a mismatch silently keeps identity photographs), and the stored=false reading |
| `image-quality-unit.spec.ts` | trimmed | 14 → 2 | 2 | the blur calibration that keeps the upload gate from refusing sharp or flat photographs stays; advisory findings, hashing, missing-view sentences and the page-based timing test go |
| `image-quality-warning.spec.ts` | deleted | 2 → 0 | - | browser spec no workflow runs; the on-device quality warning is advisory UI, and media upload is exercised by the CI-run record-edit-refusal, questionnaire-dr-web and transcript-web specs |
| `inline-create-hydration.spec.ts` | trimmed | 2 → 1 | 5,6 | kept the only create-a-record happy path in a browser (inline product create fills the required boxes and the strict stage save is accepted; the 422 it guards shipped); non-CI, needs a signed-in stack |
| `inline-record-create.spec.ts` | deleted | 3 → 0 | - | picker affordances (create offered, dialog opens, embedded editor); inline create end to end stays in inline-create-hydration; non-CI |
| `inline-record-host-unit.spec.ts` | trimmed | 41 → 2 | 2 | 17 source-text tests removed; kept the two seeds that would write a wrong link: a roster participant id never seeded as the product's artisan, and no workshop guessed |
| `island-nav-unit.spec.ts` | trimmed | 30 → 2 | 1 | kept the two role-visibility checks through NAV_ITEMS/isNavItemVisible (a volunteer gets no Admin group; an admin with admin view off gets no Settings hub or Manage users) |
| `join-cards-unit.spec.ts` | trimmed | 9 → 3 | 1,3 | the join-card grammar and check digits, damaged cards refused without echoing the secret, and which server outcomes count as membership |
| `landing-institutions-unit.spec.ts` | deleted | 9 → 0 | - | every test read source as text |
| `learned-model-offer-unit.spec.ts` | trimmed | 8 → 1 | 2 | 1 source-text tests removed; the saved trace provenance must not claim a learned model that did not run; offer gating and labels go, and the pinned digest/size check is trace-models-delivery-unit's |
| `list-all-pages-unit.spec.ts` | trimmed | 3 → 2 | 6 | kept "a picker gets every row, not the first hundred" and the repeated-page loop guard |
| `list-back-nav.spec.ts` | kept | 3 → 3 | 5,6 | CI (checks.yml). Call sites unchanged; loop arrays cut: viewports 3 to 2 (tablet dropped, it renders the phone layout), paged lists 8 to 2 (artisans, workshops; both portals), cursor lists 2 to 1 (sessions); the /search back-nav run is the only CI drive of the search page. 33 generated runs become 8 |
| `list-fetch-generation-unit.spec.ts` | deleted | 2 → 0 | - | 1 source-text tests removed; source text only: five list pages' load() stamping a generation; list staleness is not in KEEP 1-8 |
| `list-memory-url-unit.spec.ts` | deleted | 5 → 0 | - | URL list-state helper; the behaviour (Back restores page, search, row) is driven end to end by the CI spec list-back-nav |
| `live-document-unit.spec.ts` | deleted | 4 → 0 | - | live preview of the stage document while typing, splice stability and a timing budget: preview/UI and performance; the exported report is built by the server and the offline builder has its own specs |
| `local-media-download-unit.spec.ts` | trimmed | 14 → 2 | 7 | 2 source-text tests removed; kept exact mime matching and file-system-safe names for local downloads; name-format variants, button copy and source-text wiring went |
| `location-legacy-and-theme.spec.ts` | deleted | 3 → 0 | - | run by no workflow; its legacy-record test asserted copy that no longer exists and the file's shared fixtures made it all or nothing; FR keeps the two legacy-record tests |
| `location-mandatory.spec.ts` | deleted | 3 → 0 | - | run by no workflow, and its one remaining test already asserted copy the form no longer shows ("blocking location"), so it guarded nothing; the coordinate rule needs a unit test of the form's save gate |
| `location-offline-state.spec.ts` | trimmed | 3 → 1 | 2 | kept that the required State stays answerable offline; the district test asserted copy the form no longer shows |
| `location-pincode.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec (rule 8): stated-address prefill offers a person accepts or refuses on screen, plus theme/360px layout; some copy it asserts has also changed in DR |
| `location-place-search.spec.ts` | deleted | 4 → 0 | - | non-CI browser spec of the MapTiler place search on the artisan form against a live geocoder: map UI and keyboard behaviour, not a critical journey |
| `location-two-groups.spec.ts` | deleted | 8 → 0 | - | non-CI browser spec (rule 8): stated-address prefill offers a person accepts or refuses on screen, plus theme/360px layout; some copy it asserts has also changed in DR |
| `login-credential-floor-unit.spec.ts` | deleted | 1 → 0 | - | client-side length floor only; the server refuses a short password anyway, no user-visible or security loss; non-CI browser spec |
| `managed-secret-controls-unit.spec.ts` | deleted | 4 → 0 | - | 1 source-text tests removed; whether the API key panel offers Clear for a stored override: an admin UI affordance, not a security or data rule; the server owns the keys |
| `map-coverage.spec.ts` | trimmed | 8 → 1 | 2,3 | kept the admin alias write (POST body rawState/rawDistrict/stateLgd and the row leaving the list); dropped view switching, URL state, layout at 1440, filters, district panel, gaps copy and four width/theme screenshot variants (page-width covers sideways scroll) |
| `markdown-remote-image-unit.spec.ts` | trimmed | 4 → 2 | 1 | kept that stored text never fetches a remote image (inline or reference style); rendering details went |
| `market-analysis-port-unit.spec.ts` | trimmed | 4 → 1 | 3 | kept the shared market case table run against the backend golden output (web == backend == Android); dropped the fixture sanity check, the self-test of the diff helper and a check over an empty divergence set |
| `market-analysis-sum-unit.spec.ts` | deleted | 4 → 0 | - | internal pySum helper; the extreme-value sums (1e308 rows, m29-mean-compensated-sum) are in the shared case table run by market-analysis-port-unit |
| `market-findings-panel.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec of the stage 9 findings panel against a live stack: display; the analysis itself is the shared case table |
| `me-probe-unit.spec.ts` | trimmed | 5 → 2 | 1 | 1 source-text tests removed; kept the /me failure triage (a dead session signs out, a lost connection does not) and the per-session cached account being dropped with its session |
| `measurement-failure-unit.spec.ts` | trimmed | 17 → 1 | 3 | only the client-vs-backend timeout contract (reads backend ai.py) stays; failure classification and its sentences are UI copy |
| `media-accept-unit.spec.ts` | deleted | 4 → 0 | - | 1 source-text tests removed; file-chooser accept lists checked partly as source text; the server decides which types it takes |
| `media-card-layout-unit.spec.ts` | deleted | 14 → 0 | - | 12 source-text tests removed; layout classes read from source |
| `media-carousel-unit.spec.ts` | deleted | 8 → 0 | - | carousel label wording |
| `media-cdn-host-unit.spec.ts` | trimmed | 5 → 1 | 2 | 2 source-text tests removed; kept reading a CloudFront signature's expiry; a variant and a source-text CSP check went |
| `media-jobs.spec.ts` | deleted | 2 → 0 | - | browser spec run by no workflow; the media queue is an admin screen, not a critical journey |
| `media-refusal-unit.spec.ts` | trimmed | 7 → 2 | 2 | kept wrapped-error classification and MediaBatchError keeping every failure; the per-arm copy loop (3.7 s in CI) and wording tests went |
| `media-repository-picker-unit.spec.ts` | trimmed | 26 → 2 | 2 | 5 source-text tests removed; kept the attachment ceiling (takes what fits, hands back the rest, refuses when already over); picker wording, labels and source text went |
| `media-rows-batch-unit.spec.ts` | trimmed | 6 → 3 | 2,3 | kept splitting past the server's ceiling, the fallback for a server with no batch route, and one broken row not costing the others; request-coalescing details went |
| `media-transcribe-choice-unit.spec.ts` | trimmed | 7 → 6 | 2 | 1 source-text tests removed; the transcription request each upload and queued upload carries (KEEP 2); F4 and F7 lost their component source checks; only carrier of @qf:F2, F3, F4, F6 and F7 in both portals |
| `media-url-refresh-unit.spec.ts` | trimmed | 38 → 7 | 2 | 9 source-text tests removed; kept expiry detection, the 403 refresh, the loop guard and terminator, the single re-read, the budget stop and the end-to-end expired-url path; the 22 edge variants went |
| `media-url-scheme-unit.spec.ts` | trimmed | 2 → 1 | 1 | kept that no hostile media url reaches a clicked anchor |
| `merge-table-unit.spec.ts` | trimmed | 5 → 2 | 2,3 | 1 source-text tests removed; kept the survivor defaults (server defaults win) and the choices payload (locked Aadhaar row and unoffered choices are not sent) |
| `ministry-admin-delete.spec.ts` | deleted | 4 → 0 | - | non-CI browser spec (live stack) of where Delete is drawn for a Ministry Admin vs a designer; the delete gates are pinned by content-admin-unit and enforced by the server; not one of the critical journeys |
| `ministry-dashboard-unit.spec.ts` | deleted | 34 → 0 | - | 8 source-text tests removed; switch labels and options, progress and summary sentences, and source text of polling, aria and layout on the ministry dashboard; no permission, data or contract check (option values are compared with literals, not the server) |
| `ministry-desk-collapse-unit.spec.ts` | deleted | 10 → 0 | - | 2 source-text tests removed; desk count summary, plurals, fold preference in storage and source text of storage wrapping: dashboard copy and UI state, no permission or data rule |
| `ministry-desk-unit.spec.ts` | trimmed | 23 → 3 | 1 | 5 source-text tests removed; kept the desk audience per tier, the row-equals-route-guard matrix (every tier, every row) and the approval route gate per tier with APPROVAL_AUTHORITY_ROLES; stripped the nav source-text expects from the sign-off test |
| `ministry-exports-unit.spec.ts` | trimmed | 10 → 2 | 1 | 1 source-text tests removed; kept who manages the packs (whole-estate tiers only) and the feature switch being off by absence |
| `ministry-people-unit.spec.ts` | trimmed | 18 → 2 | 3 | 7 source-text tests removed; kept the two server/client contract reads: the keys the client reads are still sent by the route, and the three people paths match the router |
| `ministry-surface-unit.spec.ts` | deleted | 12 → 0 | - | 7 source-text tests removed; ministrySurface decides the purple ministry theming of a route, plus a guard-table row count and CSS selectors: styling, not a permission (the guards themselves are tested elsewhere) |
| `model-viewer-unit.spec.ts` | trimmed | 10 → 2 | 3 | the Android viewer bundle hash matches the web sources and Android's model format list equals the web's (enum set); viewer format sniffing, three.js loaders and source reads go |
| `naming-unit.spec.ts` | trimmed | 13 → 8 | 3 | kept the shared session-title contract table, every naming-golden table check, and the estimated-time rule (SESSION_DATE/UPLOAD_TIME sources and the timeKnown overload are their own branches, not all in the table); dropped fixture sanity checks, the naming phone display formatter and leaf cases the golden rows cover |
| `nav-responsive-unit.spec.ts` | deleted | 13 → 0 | - | source-text checks of nav layout classes, sheet titles and header markup |
| `nav-responsive.spec.ts` | deleted | 11 → 0 | - | non-CI browser spec: nav layout per viewport |
| `nav-sheet-scroll.spec.ts` | deleted | 4 → 0 | - | non-CI browser spec: nav sheet scrolling and focus |
| `not-found.spec.ts` | deleted | 4 → 0 | - | 404 page rendering; not a critical journey and run by no workflow |
| `notifications-unit.spec.ts` | trimmed | 6 → 2 | 1,3 | 1 source-text tests removed; kept the four notification routes (shared contract) and safeLink (a notification link never leaves the app); dropped bell label, relative-time wording and list-state helpers |
| `notify-delivery-unit.spec.ts` | deleted | 6 → 0 | - | ministry desk badge row, e-mail preference defaults, sanction/delivery sentences, address splitting and the hand-on offer: nav listing, copy and UI offers; the server decides and refuses every approval and delivery |
| `offline-possible-duplicate-unit.spec.ts` | trimmed | 4 → 2 | 2 | 1 source-text tests removed; kept the outbox entry rewrites: Same person attaches to the existing record, Different person re-sends with the candidates acknowledged |
| `offline-reference-cache-unit.spec.ts` | trimmed | 47 → 11 | 1,2,3 | 1 source-text tests removed; kept: workshop-internal lists keyed per workshop, grant lists never cached and loaded live, a future-build cache record refused, only a decision to unfile becomes an explicit null on the wire (and a one-picker form cannot clear the other), and dangling-reference recognition feeding the re-pick |
| `offline-report-behaviour-unit.spec.ts` | trimmed | 22 → 6 | 1,3,5,7 | 9 source-text tests removed; kept: a kept report copy is served to no other account and to nobody signed out, the draft is read the way the server reads a workshop, the report file name, and the offline assets sitting under paths the worker caches |
| `offline-report-files-unit.spec.ts` | trimmed | 5 → 3 | 5 | kept the offline report export: a .docx and a .pdf built from the shared fixture, and the no-Latin-font failure path |
| `offline-report-parity-unit.spec.ts` | trimmed | 8 → 4 | 3 | kept the shared report-parity fixture cases (meta, blocks, warnings) and the registry guard |
| `oidc-sign-in-unit.spec.ts` | trimmed | 17 → 9 | 1,3 | 2 source-text tests removed; kept PKCE S256 and nonce digest, the RFC 7636 vector, the sign-in body, state/replay/stale refusal, web fragment carrying only code/state/error, app and pw state hand-offs, the callback route's no-store/no-referrer headers and the Android scheme contract |
| `otp-code-input-unit.spec.ts` | trimmed | 12 → 4 | 1 | kept typing a full code, pasting it, OS autofill of the one-time code, and the completeness check that fires submission: a regression here blocks every two-step sign-in |
| `outbox-account-bound-unit.spec.ts` | kept | 3 → 2 | 1 | 1 source-text tests removed; the offline outbox is sent only by the account that queued it and the next account sees only its own entries (privacy) |
| `outbox-client-key-unit.spec.ts` | trimmed | 11 → 2 | 2 | 5 source-text tests removed; kept that the four guarded offline creates get an idempotency key and a correction never does, so a replayed create cannot duplicate a record |
| `outbox-drain-triage-unit.spec.ts` | trimmed | 44 → 7 | 2,6 | 9 source-text tests removed; kept the drain's data paths: a server-refused media batch is kept by the as-thrown reading (the shipped jam), empty files split out, partly refused files kept, a background 401 neither navigates nor drops the staged-object journal, an unreadable store is not reported as an empty queue, and a create with a stored createdId is not replayed |
| `outbox-schema-skew-drain.spec.ts` | kept | 1 → 1 | 2 | the only test that drives the real drain re-sending a queued record refused by an earlier run and then settling (no unit test runs syncOutbox through a re-send) |
| `overlay-layering-unit.spec.ts` | deleted | 16 → 0 | - | source-text checks of z-index rungs, row roles, spinner wiring and scroll lock |
| `page-width.spec.ts` | kept | 1 → 1 | 6 | CI (checks.yml). Call site unchanged; the theme loop is cut to light only (colour does not change width); 10 routes x 3 widths kept. 60 generated runs become 30 |
| `pagination-unit.spec.ts` | deleted | 3 → 0 | - | pager copy (Page n of m, record counts) |
| `password-change-enforcement-unit.spec.ts` | trimmed | 18 → 9 | 1,2,3 | 2 source-text tests removed; kept gated 401 keeping the session, the gate flag and listener, an ordinary 401 ending the session, gated refusals kept by the media queue, wrong current password keeping the session, rotation never taking a token (header or body), the server's session header contract and the replaced-token race |
| `photo-intake-cap-unit.spec.ts` | trimmed | 10 → 3 | 2,3 | 2 source-text tests removed; a media list never grows past its declared or the server's default ceiling, and the import carries each field's ceiling; variants and the source-text check go |
| `photo-intake-confirm.spec.ts` | deleted | 3 → 0 | - | browser spec no workflow runs; it signs in through the legacy localStorage token key and waits for copy the photos page no longer shows ('This workshop records N dated entries'), so it guards nothing |
| `photo-intake-ranking-unit.spec.ts` | trimmed | 24 → 2 | 2 | the bulk import drops no picked photo and proposes the right registry row; ranking variants, evidence copy and timezone variants go |
| `photo-measure-ui.spec.ts` | deleted | 2 → 0 | - | browser spec no workflow runs and it signs in through the legacy localStorage token key; the measurement maths stays in photo-measure.spec.ts |
| `photo-measure-unit.spec.ts` | trimmed | 39 → 10 | 2,3 | one case each for scale and rectified lengths, the refusals that would otherwise give a wrong number, rounding, unit conversion and the method marker; solver internals and variants go |
| `photo-quality-gate-unit.spec.ts` | trimmed | 33 → 7 | 2,3 | 3 source-text tests removed; the gate never refuses a sharp, flat, unknown-checksum or near-duplicate photo, the stage 21 flag rows it writes, and the web/Android floors stay; refusal copy, progress words and FieldInput source reads go |
| `photo-scale-unit.spec.ts` | trimmed | 6 → 5 | 2 | the scale and its composition into working pixels, and the SVG/PDF/EPS/DXF downloads that carry it, stay; the size label copy goes |
| `plan-ministry-followups-unit.spec.ts` | trimmed | 13 → 4 | 2,3 | 2 source-text tests removed; kept the copy-mark request body, the push settlement into a copied stamp, the round-trip race keeping the newer mark, and the copy-sync-keep flow (offline stage sync) |
| `process-refusal-a11y-unit.spec.ts` | deleted | 7 → 0 | - | source-text checks of aria ids and live regions on the process form |
| `progress-indicator-unit.spec.ts` | deleted | 4 → 0 | - | progress bar colours, contrast and size read from source |
| `protected-password-gate-unit.spec.ts` | deleted | 16 → 0 | - | 9 source-text tests removed; source text of where AppShell draws the gate plus the trivial mustChangePassword getter; the server enforces the forced change |
| `provider-order.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec of the transcription provider ordering panel: admin settings UI, not a critical journey; the server gates the provider-order write |
| `public-page-401-unit.spec.ts` | trimmed | 3 → 1 | 1,6 | kept the shipped regression: a 401 on the public landing page drops the dead token and never navigates away |
| `qr-decode-unit.spec.ts` | trimmed | 17 → 3 | 2 | a decoded code becomes a record reference: kept conformance with an independent encoder, refusal beyond the error-correction budget (never a guessed identifier) and one photograph through the image pipeline; dropped camera-robustness variants, refusal wording and round-trips workshop-codes.spec.ts already covers |
| `qr-surfaces-unit.spec.ts` | trimmed | 17 → 4 | 1,2 | 6 source-text tests removed; kept the scan-to-reference write guards: out-of-scope record never offered, no existence leak, only a matching id is chosen, a stale scan writes nothing; dropped four source-text mount checks, a pre-network type check (the lookup then finds nothing) and notice copy |
| `questionnaire-artisan-scope-unit.spec.ts` | trimmed | 17 → 3 | 3 | 2 source-text tests removed; kept the roster request scope (plural workshopIds, absent means every artisan) and the interview set key that keeps two workshops apart; picker, wording and ordering tests went |
| `questionnaire-bottom-actions.spec.ts` | deleted | 1 → 0 | - | layout check that a primary action clears the bottom bar at several viewports; layout is not in KEEP 1-8 |
| `questionnaire-capture.spec.ts` | deleted | 5 → 0 | - | the legacy capture screen against a live stack, run by no workflow; the v2 capture is covered by questionnaire-dr-web and questionnaire-interview-live |
| `questionnaire-chips-unit.spec.ts` | trimmed | 5 → 1 | 3 | kept the canonical filter query read and written against the shared vectors; chip labels, days and toggles went |
| `questionnaire-dark-contrast-unit.spec.ts` | deleted | 3 → 0 | - | 2 source-text tests removed; the only test left checked the contrast checker itself; the check it served was source text and went in the first pass |
| `questionnaire-dr-v2-stack.spec.ts` | kept | 10 → 10 | 2,3,5 | the questionnaire against a real stack in CI, and the only carrier of eleven feature markers |
| `questionnaire-dr-web-unit.spec.ts` | trimmed | 24 → 16 | 1,2,3 | kept file hashing, subject keys, group answer bodies, the lock rule, guest bodies, bundles, per-account cached forms, formatted answers, prefill, the fix tray, offline forms and the section override contract; display and wording tests went |
| `questionnaire-dr-web.spec.ts` | trimmed | 52 → 29 | 1,2,5 | kept one browser test per feature marker the registry needs, the answer lock, consent before Start and the fill-from-recording permission; duplicates of unit or stack tests, layout at 360 px and preview/drafting UI went |
| `questionnaire-edit-unit.spec.ts` | deleted | 2 → 0 | - | every test read source as text |
| `questionnaire-instrument-picker-unit.spec.ts` | deleted | 13 → 0 | - | 10 source-text tests removed; every test read component source as text |
| `questionnaire-interview-live.spec.ts` | trimmed | 22 → 7 | 2,5 | kept the live journey: create by section, offline Record by reaching the server, multi-file upload with duplicate skip, finish, a take landing after the user leaves, Change sections on a stale version and the outbox headers; UI detail tests went |
| `questionnaire-live-fixes-unit.spec.ts` | trimmed | 21 → 12 | 1,2,3 | 3 source-text tests removed; kept the legacy interview edit and create bodies (notes, status, answers, form fields, prefill only into blank boxes), the per-account stored copy, the answer lock and the server's people rule; refusal wording, a route list and a source-text test went |
| `questionnaire-offline-read-unit.spec.ts` | trimmed | 5 → 3 | 1,2 | kept the per-account offline cache isolation and the future-build guard; the notice wording tests went |
| `questionnaire-outbox-report-unit.spec.ts` | trimmed | 3 → 1 | 3 | kept the install id that the outbox headers carry; the header wiring was checked as source text and went, as did the admin diagnostics display |
| `questionnaire-queue-owner-unit.spec.ts` | kept | 5 → 4 | 1,2 | 1 source-text tests removed; queued sessions stay with the account that queued them |
| `questionnaire-queue-refused-unit.spec.ts` | kept | 3 → 3 | 2 | offline queue refusal and retry semantics |
| `questionnaire-r006-web.spec.ts` | kept | 3 → 3 | 3 | only carrier of @qf:E7, @qf:E8 and @qf:E9, which backend/tests/test_questionnaire_feature_parity.py requires; runs in its own checks.yml job |
| `questionnaire-record-by-sync-unit.spec.ts` | trimmed | 5 → 4 | 2 | kept the offline Record by conflict, retry and duplicate-upload guards; the review totals test went |
| `questionnaire-release-gaps-unit.spec.ts` | trimmed | 6 → 1 | 2 | 1 source-text tests removed; kept Fill from profile never overwriting a typed answer; pill, date and wording tests went |
| `questionnaire-reuse-unit.spec.ts` | deleted | 8 → 0 | - | 3 source-text tests removed; every test read component source as text (props passed, copy, the server literal); the server enforces reuse |
| `questionnaire-rich-text-answers-unit.spec.ts` | trimmed | 11 → 5 | 2 | 1 source-text tests removed; kept the tests that stop a transcript corrupting or misfiling a typed or formatted answer; display and spacing details went |
| `questionnaire-session-place.spec.ts` | trimmed | 3 → 2 | 5 | kept the session create and edit journey with its place and crafts; the picker listing test went |
| `questionnaire-session-redesign-unit.spec.ts` | trimmed | 10 → 3 | 2 | kept duplicate-upload skipping and the offline Record by queue and 409 replay; layout, counters and menu order went |
| `questionnaire-takes-in-place-unit.spec.ts` | trimmed | 9 → 1 | 2 | 3 source-text tests removed; kept the uploaded take keeping its media key until reload; preview and listing UI went |
| `questionnaire-upload-feedback-unit.spec.ts` | trimmed | 9 → 2 | 2,3 | kept section targets written for a whole-session take and the stale-version PATCH; wording, ordering and confirmation UI went |
| `questionnaire-voice-note-unit.spec.ts` | trimmed | 16 → 4 | 2 | 5 source-text tests removed; kept one typed-answer guard and the three file-name safety cases (Windows characters, the 255-byte cap, an empty name) |
| `questionnaire-web-imports-unit.spec.ts` | kept | 3 → 3 | 3 | import rule of the byte-identical shared questionnaire tree |
| `questionnaire-web-shell-unit.spec.ts` | trimmed | 8 → 1 | 3 | kept the create body carrying Record by; form layout, list rows and menu placement went |
| `record-completeness-focus.spec.ts` | deleted | 1 → 0 | - | focus and scroll on a completeness pill (UI); not run by any workflow |
| `record-completeness-unit.spec.ts` | trimmed | 8 → 1 | 3 | kept the web evaluator against the shared vectors |
| `record-danger-zone-unit.spec.ts` | trimmed | 5 → 2 | 1 | 1 source-text tests removed; kept who may see the delete card: every content admin and MINISTRY_ADMIN, no other role, nobody signed out |
| `record-derivations-unit.spec.ts` | trimmed | 4 → 1 | 3 | kept the age and experience derivation against the backend golden |
| `record-edit-diff-unit.spec.ts` | trimmed | 12 → 9 | 1,2 | 1 source-text tests removed; kept the edit diff (only changed and filled fields, clears, exif, create sends all), the edit-level mode, interview and measurement-method diffs and fill-only refresh |
| `record-edit-refusal.spec.ts` | kept | 1 → 1 | 2,5 | CI (checks.yml): the edit-a-record failure path; a refused save keeps the staged photo, deletes no media and sends only the changed fields with formContract |
| `record-form-dictation-unit.spec.ts` | trimmed | 24 → 6 | 2,3 | 7 source-text tests removed; kept how rich text is stored (prose byte for byte, formatted as JSON round trip, encoded block kinds, prose decoding, the multi-note join and the EXIF append) |
| `record-number-bounds-unit.spec.ts` | deleted | 3 → 0 | - | source text of min={0}, the alert banner and noValidate; the server refuses negatives |
| `record-photo-measure-unit.spec.ts` | trimmed | 29 → 9 | 2,3 | 1 source-text tests removed; kept the measured value written to the column (metric sheet, end-to-end 12 in, mm reference into inches, rounding to Decimal(10,2)) and the measurementMethods body (travels, dropped on type-over or clear, unknown column never sent, absent when nothing accepted) |
| `record-view-unit.spec.ts` | trimmed | 31 → 5 | 1 | 10 source-text tests removed; kept canUpdateRecord per tier (signed out, media, craft/workshop Professor and up, field records any sign-in) and Aadhaar/Pehchan never printed |
| `reference-hydration-unit.spec.ts` | trimmed | 27 → 7 | 2 | kept the hydration write rules: fills only the mapped boxes, never overwrites a filled box, same pick changes nothing, a gallery is seeded and never replaced, odd values skipped, undeclared or deprecated targets not written, a re-point rewrites and clears |
| `reference-repoint-clearing.spec.ts` | deleted | 6 → 0 | - | duplicates reference-hydration-unit (re-point clears, same pick, gallery exempt) and models the server in the test; no workflow runs it (no -unit suffix) |
| `registry-conditional-get-unit.spec.ts` | trimmed | 6 → 2 | 2 | 1 source-text tests removed; kept that every API read is no-store and a caller cannot override it (a stale list reads as missing records) |
| `registry-provenance-unit.spec.ts` | deleted | 6 → 0 | - | 1 source-text tests removed; notice wording |
| `remote-record-unit.spec.ts` | trimmed | 6 → 1 | 1 | 1 source-text tests removed; kept safeOpenUrl (javascript:, data: and relative URLs never become a link) |
| `report-accent-picker-drag.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec of dragging the report colour picker: colour UI |
| `report-accent.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec saving a report colour: styling, not a critical journey; report-download.spec.ts is the report export journey |
| `report-download.spec.ts` | kept | 1 → 1 | 5 | sole browser representative of the report export journey (DOCX and PDF downloaded from the report page; the API's own 200 is checked first); non-CI, needs E2E_WORKSHOP_ID |
| `report-page-label-unit.spec.ts` | deleted | 4 → 0 | - | 3 source-text tests removed; source text of an accessible page label |
| `report-pagination-unit.spec.ts` | deleted | 25 → 0 | - | 5 source-text tests removed; on-screen report preview pagination (page breaks, scaling, keep-with-next): layout; the exported DOCX/PDF is generated by the server or by the offline builder |
| `report-schedules-unit.spec.ts` | deleted | 9 → 0 | - | schedule labels, picker options, relative-time and size wording, an add-button cap the server enforces, and a path builder: copy and UI |
| `report-share-unit.spec.ts` | trimmed | 15 → 1 | 1 | 1 source-text tests removed; the filters a public share link is made with reach the create body, so the link never shows more than was chosen (KEEP 1); formatters, chart scales, expiry and Hindi copy and the opened-list paging went; make and turn off stay proved by the data-explorer.spec live-link test |
| `report-target-unit.spec.ts` | trimmed | 6 → 2 | 5 | kept the server-id resolution that lets a workshop created offline export its report (and refuses a never-synced one); dropped the trivial server-id case and the template fallback chain |
| `request-fanout-unit.spec.ts` | trimmed | 21 → 1 | 2 | 4 source-text tests removed; kept one write-then-read check: the reload after an oversight save never rides a read sent before the save, so the screen shows what was written |
| `requestable-workshops-unit.spec.ts` | trimmed | 8 → 2 | 3 | the requestable-workshops envelope decodes and every page is walked by nextOffset so the oldest workshop can be requested |
| `required-mark-unit.spec.ts` | deleted | 2 → 0 | - | asterisk rendering and a source-text caller check |
| `review-aids-unit.spec.ts` | trimmed | 20 → 3 | 1,3 | 2 source-text tests removed; kept the send-back request body, the tray cap read from the server schema, and sign-out clearing drafted review notes; dropped round-diff display, note labels, readiness chips, register links, source-text layout checks and a route-literal source-text check |
| `review-ranking-unit.spec.ts` | trimmed | 18 → 2 | 2 | 3 source-text tests removed; kept the two writes of an arrangement into stage rows (rows reordered and stamped with nothing else touched; a row the order cannot name is kept, not dropped); dropped ordering display, move helpers, labels and a source-text banner check |
| `rich-text-editor.spec.ts` | deleted | 7 → 0 | - | non-CI browser spec; the stored rich-text round trip (marks, tables, images, dictation not flattening prose) is unit-tested in record-form-dictation-unit and questionnaire-rich-text-answers-unit |
| `rich-text-emptiness-cache-unit.spec.ts` | deleted | 3 → 0 | - | internals of a speed cache (object identity, dev-only freeze); emptiness feeds completeness, not writes |
| `rich-text-toolbar-layout.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec: toolbar docking and layout |
| `role-ladder-parity-unit.spec.ts` | deleted | 4 → 0 | - | ROLE_RANK keys and numbers vs deps.py are checked by backend test_role_ladder_parity (ranked mirror with the server's numbers) and docs check-docs checkRoleParity; label spelling is cross-client wording; ROLES_BY_RANK order follows from the numbers |
| `roster-filters-unit.spec.ts` | trimmed | 56 → 3 | 3,5 | 12 source-text tests removed; kept three representatives of the roster request: the default request is unchanged (the shipped req 30 regression), one named date range per request, and a filtered roster's link round-trips |
| `roster-names-and-sign-ins-unit.spec.ts` | deleted | 4 → 0 | - | which name and sign-in label a roster row prints: display copy, no permission or data rule |
| `scan-dispatch-unit.spec.ts` | trimmed | 4 → 1 | 1,3 | kept the shared scan-dispatch table (fixture also read by Android; asserts secrets and Aadhaar digits never echo); dropped three single cases of classification and the offline outcome |
| `scan-parity-unit.spec.ts` | kept | 2 → 2 | 3 | cross-client and cross-portal parity: Android reads the web's scan-dispatch fixture byte for byte, and the shared scan files equal the other portal's (CROSS_PORTAL_PEER_REPO is set in checks.yml); byte-identical in FR |
| `schema-refusal-unit.spec.ts` | trimmed | 5 → 2 | 2,3 | kept the two core cases (an unknown key is a schema refusal, a validator refusal is not); design-workshop-schema-skew.spec.ts was deleted on the strength of this file |
| `schema-skew-retry-unit.spec.ts` | trimmed | 8 → 4 | 2 | kept blocksRetry: a person-clearable refusal binds, a skew refusal is not re-sent by its own run but is by the next, and a body with an unknown key plus a bad field is re-attempted |
| `search-peer-capability-unit.spec.ts` | trimmed | 2 → 1 | 3 | kept that the both-portals search is offered from the server's availability flag (response contract) |
| `searchable-select.spec.ts` | deleted | 10 → 0 | - | non-CI browser spec of the dropdown control (focus, filtering, layout, screenshots): UI behaviour |
| `select-virtual-unit.spec.ts` | deleted | 9 → 0 | - | list virtualisation maths, scroll-into-view and source-text aria/hit-size checks |
| `service-worker-rsc-key-unit.spec.ts` | deleted | 4 → 0 | - | every test read source as text |
| `set-password-link-token-unit.spec.ts` | trimmed | 11 → 6 | 1 | 3 source-text tests removed; kept the link-token address table, the address never keeping the token, the POST-body check, no GET fallback on a refusal (three representative statuses) or when unreachable, and the scrub-before-check order |
| `set-password-session-unit.spec.ts` | trimmed | 5 → 1 | 1 | kept the guard that redeeming a password link clears the browser's existing session before the way out is drawn |
| `sharing-multiselect.spec.ts` | deleted | 7 → 0 | - | non-CI browser spec of the multi-person share picker; the grant scope rules stay in sharing-scope-unit |
| `sharing-scope-unit.spec.ts` | trimmed | 15 → 12 | 1,3 | kept scope keys, standings, covers, classifyChange and scopeRemoval (who loses access to what when a data-access grant changes) |
| `signed-out-routes-unit.spec.ts` | trimmed | 4 → 1 | 1 | 1 source-text tests removed; kept the signed-out route list (the auth boundary of the client) |
| `sketch-chooser-sentences-unit.spec.ts` | deleted | 6 → 0 | - | every test pins chooser copy or reads the page source; not in KEEP 1-8 |
| `sketch-compare-unit.spec.ts` | deleted | 11 → 0 | - | comparison view, progress bar, zoom/pan geometry and copy; UI not in KEEP 1-8 (the stage list is pinned by trace-conformance-unit) |
| `sketch-export-formats-unit.spec.ts` | trimmed | 11 → 2 | 2 | the geometry fed to the PDF/EPS/DXF writers and the downloaded file's name, type and header through the panel's export path stay; format-table copy, source reads and edge cases go |
| `sketch-frame-geometry-unit.spec.ts` | deleted | 11 → 0 | - | crop-box drag geometry, presets and a source-text check; UI geometry not in KEEP 1-8 |
| `sketch-frame-sharpen-unit.spec.ts` | trimmed | 14 → 11 | 4 | tests of frontend/lib/trace/imageEdit.ts, a file in shared/trace-engine.sha256 that no engine-pass spec exercises; left for the trace engine owners, only the FramePanel source read, the edit-sentence copy and the bound constants go |
| `sketch-rectify-ui.spec.ts` | deleted | 1 → 0 | - | browser spec no workflow runs, needs a seeded live workshop; sketch straightening is not a critical journey |
| `sketch-rectify.spec.ts` | deleted | 28 → 0 | - | no workflow runs it (no -unit suffix); sketch-plate straightening makes a derived image and never touches the photograph, not in KEEP 1-8 |
| `sketch-tentative-unit.spec.ts` | deleted | 8 → 0 | - | 1 source-text tests removed; display order of tentative rows; UI not in KEEP 1-8 |
| `sketch-trace-options-unit.spec.ts` | trimmed | 27 → 3 | 1,2 | 1 source-text tests removed; the attached/downloaded SVG's path data, document and the no-identifying-data rule stay; the parameter table, preset notices, preview resampling and file-name variants go |
| `sketch-trace-panel.spec.ts` | deleted | 22 → 0 | - | browser harness no workflow runs (no -unit suffix, not in any CI list); media upload is covered by CI-run specs and the export bytes by sketch-export-formats-unit |
| `sketches-hub-guard-unit.spec.ts` | trimmed | 8 → 7 | 1 | who may open the hub, and no design-workshop page is hidden in the menu yet open at the URL; ROLES and its user stay for test_role_ladder_parity |
| `sketches-parity-matrix-unit.spec.ts` | deleted | 7 → 0 | - | checks a markdown matrix's citations and an Android file's call names as text; a docs check, not KEEP 1-8 |
| `sketches-persistence-unit.spec.ts` | trimmed | 14 → 4 | 2 | 9 source-text tests removed; a sync pass never reports an all-clear while work is left, and the rating outbox replays only requests the server never saw |
| `spoken-language-unit.spec.ts` | trimmed | 6 → 1 | 3 | kept that an upload carries the chosen language in its metadata, only for audio or video; picker order and wording went |
| `spoken-language.spec.ts` | deleted | 6 → 0 | - | browser spec run only by the old release-0.0.4 targeted workflow; transcript language display and picker UI; the upload metadata stays in spoken-language-unit |
| `stage-capture-unit.spec.ts` | trimmed | 19 → 4 | 2 | 3 source-text tests removed; kept the four that would overwrite or lose typed data: auto-numbering never touches existing numbers, a typed legacy days-attended stands, a suggestion fills only blank boxes, and suggested rows get distinct client keys |
| `stage-completeness-live.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec of the required-field count display |
| `stage-craft-picker-unit.spec.ts` | deleted | 3 → 0 | - | 1 source-text tests removed; craft search grouping in the stage picker; craft search is kept in craft-catalogue-unit |
| `stage-document-preview-unit.spec.ts` | deleted | 8 → 0 | - | stage slice of a document template preview and its load deadline; display only |
| `stage-entry-merge-unit.spec.ts` | trimmed | 13 → 4 | 2,3 | kept the merge flag on the wire: a never-read stage's singleton and collection rows go as MERGE, a blank never unlocks a merge send that would blank the server's value, and a read stage carries no flag so a cleared field is cleared |
| `stage-field-memo-unit.spec.ts` | deleted | 6 → 0 | - | 2 source-text tests removed; which fields re-render on a sibling's keystroke; rendering performance |
| `stage-fold-unit.spec.ts` | trimmed | 14 → 6 | 2 | kept the fold's data rules: it earns sweep authority while keeping the pending deletion, a local answer (even an empty one) wins, a held row is not added twice, an emptied collection is not folded back (design-workshop-stale-rows was deleted relying on it), and a sweep-only fold still produces its warning |
| `stage-form-speed.spec.ts` | deleted | 1 → 0 | - | non-CI performance measurement needing a local Postgres container |
| `stage-help-dictate-unit.spec.ts` | deleted | 7 → 0 | - | 2 source-text tests removed; help toggle and microphone button placement and naming; layout and accessibility copy |
| `stage-help-dictate.spec.ts` | deleted | 1 → 0 | - | non-CI browser spec of microphone placement |
| `stage-input-methods-unit.spec.ts` | trimmed | 20 → 2 | 1,2 | 7 source-text tests removed; kept the Pehchan capture resolving to the card box and never the Aadhaar box (registry tripwire), and the numbered-list text surviving a round trip unchanged |
| `stage-media-note-unit.spec.ts` | trimmed | 20 → 2 | 2,3 | 3 source-text tests removed; kept that a designer's own prose is never stripped as a control-written clause, and the measurement-grid marker's one shared spelling (inline-record-host-unit's grid-marker test was deleted relying on it) |
| `stage-offline-tools.spec.ts` | deleted | 2 → 0 | - | non-CI browser spec of lazy tool loading offline; display resilience only |
| `stage-read-race-unit.spec.ts` | trimmed | 3 → 1 | 2 | kept that a server read sent before a push completed is stale, so it cannot overwrite the pushed draft |
| `stage-record-embed-unit.spec.ts` | deleted | 37 → 0 | - | 15 source-text tests removed; embedded record-form layout, field grouping and source-text wiring of the stage embed; the leave guard is driven by back-control.spec.ts |
| `stage-ref-multiselect-unit.spec.ts` | trimmed | 32 → 3 | 2 | 7 source-text tests removed; kept that held values survive: a stored id missing from the answer is still drawn, the cap keeps what is already held first, and every held value of any shape round-trips |
| `stage-ref-tentative-unit.spec.ts` | deleted | 11 → 0 | - | 3 source-text tests removed; notice sentences about list order and caps; copy |
| `stage-refusal-placement-unit.spec.ts` | trimmed | 32 → 6 | 2,3 | kept that no server refusal of a stage save is lost: placed and unplaceable refusals both accounted for, a refusal on a deleted row reported, a captured API response decoded, an empty-map refusal never shown as a clean save, and the _row wire key read and counted |
| `stage-save-outcome-unit.spec.ts` | trimmed | 12 → 3 | 2,3 | kept that a refused local write stays armed for retry, the submit 422 result reaches the boxes, and a bare-string 422 (the schema-skew shape) is not read as a save result |
| `stage-slice-unit.spec.ts` | trimmed | 6 → 2 | 3 | kept the two loops over shared/report-parity/stage-slice-vectors.json, which Android's DwStageSliceTest reads too |
| `stage-sweep-authority-unit.spec.ts` | trimmed | 8 → 5 | 2 | kept who may delete server rows: a never-read stage withholds its sweep, a read stage still deletes, no deletion means no sweep, and a withheld deletion survives while a carried one is spent |
| `stage19-attendance-signature.spec.ts` | deleted | 2 → 0 | - | non-CI browser spec; the stage save journey is kept in design-workshop-stage-integrity.spec.ts and the signature pad is a capture widget |
| `standard-values-parity-unit.spec.ts` | trimmed | 6 → 5 | 2,3 | kept the shared phone, list, material and language-name vectors, and both dropdown readers that keep a stored value on edit (language legacy value first; tradition retired code read as its successor, else ToolForm would save it blank); dropped the byte-equality check backend test_the_web_copy_is_the_same_bytes already makes |
| `storage-transport-diagnosis-unit.spec.ts` | trimmed | 18 → 1 | 2 | kept that a storage transport failure is still 'unreachable', so the drains keep the designer's bytes |
| `straight-tick-unit.spec.ts` | deleted | 4 → 0 | - | 2 source-text tests removed; curved-tick icon ban (source scan) and coverage cell tick: icon/visual rule, not a security or naming guard |
| `submission-readiness-unit.spec.ts` | deleted | 12 → 0 | - | the readiness list and its summary sentence; the server decides whether a workshop can be submitted |
| `submission-readiness.spec.ts` | deleted | 3 → 0 | - | non-CI browser spec of the readiness list display |
| `task-badge-unit.spec.ts` | deleted | 16 → 0 | - | 3 source-text tests removed; open-task badge request cost parameters, count sentence copy and source text of where the badge is drawn and polled; the server scopes the tasks it returns |
| `task-picker-cap-unit.spec.ts` | deleted | 11 → 0 | - | 5 source-text tests removed; cut-list notice copy and source text of a pinned picker scope |
| `text-format-parity-unit.spec.ts` | trimmed | 10 → 5 | 3,2 | kept the shared text-format vector table (coverage + web==table), legacy and unshowable stored phone values, and unknown formats enforcing nothing |
| `toggle-semantics-unit.spec.ts` | deleted | 6 → 0 | - | switch aria, key list, colours and contrast, and source-text markup checks |
| `tool-artisan-surfaces-unit.spec.ts` | trimmed | 6 → 1 | 2 | 2 source-text tests removed; kept that the tool edit form keeps every linked artisan on offer (else a save drops the link) |
| `tool-record-links-unit.spec.ts` | trimmed | 27 → 3 | 2 | 14 source-text tests removed; kept the queued-body rewrite on a re-pick (list rewritten with the column, none drops the id, no duplicate) |
| `tool-scope-parity-unit.spec.ts` | trimmed | 3 → 1 | 3 | kept the shared tool-scope vectors loop (web leg of the web/backend/Android contract) |
| `transcript-contract-unit.spec.ts` | trimmed | 15 → 9 | 1,3 | transcript view shape, copy/export vectors, status enum with permission-gated actions, link sanitiser, golden file names and the English contract (KEEP 1, 3); wording, formatters and karaoke went |
| `transcript-insights-unit.spec.ts` | trimmed | 10 → 1 | 3 | 4 source-text tests removed; kept one @qf:H1 test, the only web carrier of that marker once the FR copy goes; batching and polling details went |
| `transcript-preview-unit.spec.ts` | trimmed | 7 → 1 | 3 | the shared transcript contract's preview vectors, parsed from the server's Markdown (KEEP 3); speaker colours, palette, hash and snippet formatting went |
| `transcript-refine-unit.spec.ts` | trimmed | 3 → 1 | 1 | kept who may refine a stored transcript (uploader and content admins only), which carries @qf:R1 |
| `transcript-web-imports-unit.spec.ts` | trimmed | 5 → 4 | 3 | import rule, module list, manifest and peer parity of the byte-identical shared transcript tree (KEEP 3); the file-list check went |
| `transcript-web.spec.ts` | trimmed | 34 → 8 | 1,2,5 | inert hostile Markdown (KEEP 1, now desktop only), read-only reader gets no edit controls (KEEP 1), speaker, turn and English writes with their bodies (KEEP 2, 3), the Markdown download name, and the only carriers of @qf:F1 and F5; copy, clipboard, karaoke, marks, colours, reading mode and the other viewport variants went |
| `truncation-vocabulary-unit.spec.ts` | deleted | 11 → 0 | - | wording of the capped-list notices |
| `two-factor-unit.spec.ts` | trimmed | 5 → 3 | 1 | kept code-kind routing (authenticator vs recovery code), telling a challenge from a session, and the recovery-code download holding every code |
| `two-step-switch-unit.spec.ts` | trimmed | 8 → 1 | 1 | kept the rule that an unfinished setup never shows two-step as On (a false sense of protection) |
| `unified-search-unit.spec.ts` | trimmed | 11 → 3 | 3,5 | 2 source-text tests removed; kept the search type vocabulary read from cross_portal.py, the /search/unified request and its 404 legacy fallback, and the paging/scope query string; dropped result merge order, highlight slicing, routing heuristics, status copy and Android scoring parity (display) |
| `upload-landing-unit.spec.ts` | trimmed | 2 → 1 | 2 | kept that a completion finding no file in storage asks the client to upload again |
| `usage-figures-unit.spec.ts` | trimmed | 23 → 1 | 1 | kept the one usage-consent gate check (a malformed gate is never read as permissive); dropped chart maths, tick and rate wording, consent labels and a source-text copy ban |
| `users-provisioning-unit.spec.ts` | trimmed | 31 → 9 | 1,3 | 2 source-text tests removed; kept the creation ceiling (strictly below one's tier), the row-offer matrix for ministry admin, admin and promoter tiers, self/peer/above standing, untrimmed password reading, and the three account-write request bodies |
| `validation-copy-unit.spec.ts` | deleted | 3 → 0 | - | validator messages rewritten into plain copy; wording only |
| `vendor-prefix-order-unit.spec.ts` | deleted | 2 → 0 | - | CSS declaration order in globals.css |
| `web-request-fixtures-unit.spec.ts` | kept | 4 → 4 | 3 | generator and pin of shared/web-request-fixtures.json, which backend/tests/test_request_dto_contract.py validates against the routes; plus no blank text on create and no blank derivable name over every builder |
| `web-surface-gaps-unit.spec.ts` | deleted | 19 → 0 | - | 12 source-text tests removed; source-text checks of a stage name, a delete control and a tracing panel, plus dictation-allowance request caching: wiring and performance; the server gates comment deletes and dictations |
| `weekly-digest-unit.spec.ts` | trimmed | 8 → 2 | 1,3 | 1 source-text tests removed; kept the digest routes (shared contract) and the row filter that drops off-site links; dropped card copy, tiles, the optimistic toggle and the week title |
| `workshop-analytics-unit.spec.ts` | deleted | 5 → 0 | - | rate formatter (em dash vs percentage); display only, the server withholds the rate |
| `workshop-codes-ui.spec.ts` | kept | 11 → 11 | 1 | non-CI and mostly scan UI, but module-level fixture state makes it all or nothing, and it holds the only check that the QR scanner stops every camera track when the screen is left (privacy) and that an unknown code reveals nothing about a record; restored whole from the base; only edit: an unused type Quad import removed (TS6133) |
| `workshop-codes-unit.spec.ts` | trimmed | 27 → 13 | 1,2,3 | cross-client QR contract: every mask module matches the qr-reference.json fixture the Android DwQrEncodeTest also pins, the code grammar/check digits/versions/letter table, the anti-PII and device-local gates (with the handset prefix read from StageSchema.kt), refusals that never reveal a record exists, and no silent truncation |
| `workshop-openability-unit.spec.ts` | deleted | 8 → 0 | - | decides which 404 screen a workshop page shows; UI only, nothing written |
| `workshop-page-size-unit.spec.ts` | deleted | 1 → 0 | - | every test read source as text |
| `workshop-picker-unit.spec.ts` | trimmed | 24 → 5 | 2 | 13 source-text tests removed; an existing record keeps the workshop it is filed under: stored routing wins over the role default, a late type list or a retired type cannot move where it saves |
| `workshop-post-holder-readonly-unit.spec.ts` | trimmed | 38 → 11 | 1,3,7 | 13 source-text tests removed; post-holder holds: who is asked and how posts are read, the three hold states, record filing, a file workshops read as the server MEDIA_TAG, file/upload/review-edit holds; the mutating-file-call sweep restored from the base, and the MEDIA_SCREENS file-write hold loop it refers to kept by this pass so the sweep has the screens it names |
| `workshop-provenance-unit.spec.ts` | trimmed | 10 → 3 | 1 | the provenance page is refused to a designer and a professor and open to the two admin tiers, while the designer keeps the workshop itself |
| `workshop-reader-media-unit.spec.ts` | trimmed | 13 → 2 | 1,3 | 3 source-text tests removed; a reader's files are requested through the inspection or oversight prefix it is authorised on, and the inspection list sends only the filters that are set |
| `workshop-type.spec.ts` | deleted | 1 → 0 | - | non-CI spec that drives the API; the workshop type store/filter/422 contract is in backend/tests/test_workshop_types.py |
| `write-body-unit.spec.ts` | trimmed | 5 → 4 | 2,3 | the write body rules every create and update goes through: blanks dropped on create (location carried, which location-mandatory's deletion relied on), explicit blanks kept on update, derivable names never sent blank |
| `zz-map-scopes.spec.ts` | deleted | 6 → 0 | - | non-CI screenshot spec of the map against a local backend (module-level session state); map behaviour is covered by the CI spec map-coverage; not a critical journey |
| `zz-ministry-dashboard-live.spec.ts` | deleted | 2 → 0 | - | non-CI live check that ministry dashboard cards load; not one of the critical journeys, no CI workflow runs it |
| `zzz-skeptic-offline-link.spec.ts` | deleted | 2 → 0 | - | non-CI investigation probe (console logs, dev password default); the offline and transient-500 create keeping workshopId is pinned by design-workshop-create-idempotence-unit "the WHOLE header reaches the local draft" |
| `zzzz-bd-probe.spec.ts` | deleted | 1 → 0 | - | probe that the @ alias resolves in node and a constant equals 5; every other unit spec exercises the alias |
