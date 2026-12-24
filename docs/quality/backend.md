# Backend code quality audit: designer-portal

Audit of `backend/` and `scripts/` on 2026-12-12. It was measured against the engineering-practices and backend-practices rules, the naming convention, and the security-audit skill in its guidance mode. That covered route authorisation, secrets and configuration, raw SQL and error handling; it was not the skill's full audit workflow.

- **Base.** Every `file:line` below is taken at `integration/release-dr` ff4bccd8, before the fixes on `quality/backend`.
- **Companion.** The same audit for documentation-portal is in that repository at `docs/quality/backend.md`.

## How it was measured

| Check | Tool | Notes |
|---|---|---|
| Lint | ruff 0.17.7 with the repository's `backend/pyproject.toml` | CI gates `backend/` with this same config. |
| Types | mypy 2.4.1 | At the time of this audit neither portal configured a type checker, so this was an ad hoc lenient run: `ignore_missing_imports`, prisma not followed, Windows platform. `backend/pyproject.toml` now carries the configuration (see H2). |
| Dead code | vulture 2.16, then a whole-word `git grep` of each name | The grep covered `backend`, `scripts`, `frontend`, `android`, `shared`, `infra`, `docker` and `.github`, in both portals' worktrees. |
| Structure | an AST pass over `backend/app` | Measured file and function sizes, positional parameters, nesting, broad `except` handlers, awaited database calls inside loops, `find_many` without `take`, and the route decorators with their dependencies. |
| Raw SQL | ruff S608 | |
| Duplication across portals | file-by-file comparison with documentation-portal | Excludes the manifest-pinned files. |

Two caveats apply to these measurements:

- **The CodeGraph index was not used for proof.** It follows `main`, which is 269 commits behind this base, so every "zero references" claim rests on the grep instead.
- **No test suites ran.** pytest needs a database. Two new tests need none and were run alone with `--noconftest`:
  - `tests/test_env_file.py` passes (deleted in the second test prune, 2026-12-24).
  - `tests/test_artisan_duplicates_remote_view.py` passes on the fix and fails on the base version of `routes/artisan_duplicates.py`.

### Verifying each fix

After every fix commit, the following were checked:

- `ruff check .` in `backend/` still reports zero findings.
- `python -m compileall app` still compiles.
- The mypy output was diffed against the baseline, which counted 439 errors in 138 files. Each fix only removed errors and none added one. The total is now 435.

## Fixed on `quality/backend`

| Commit | Kind | What |
|---|---|---|
| 6aa48856 | Bug, one line | `GET /api/artisan-duplicates/{pair_id}` raised `AttributeError` (a 500) for every `CROSS_PORTAL` pair while cross-portal identity was on. See finding H1. It has a regression test and a `failing_first.json` entry that proves the test fails on the base. |
| ddfb0f29 | Dead code | 41 functions, methods, classes and constants with no reference in either portal are deleted, together with the imports only they used. |
| b07889a6 | Dead code, reverted in part | `questionnaire_transcription.requeue_held` and `HELD_STATUSES` are restored. `enqueue` does hold recordings for consent, and `requeue_held` is the release path that finding M6 needs. That leaves 39 deletions, listed below. |
| b2ce1652 | Duplication | `ai_features/settings.py` and `services/identity_ocr.py` each carried an AST-identical `.env` reader (`_env_file_candidates`, `_read_env_file`, `_merged_environment`). Both now call `app/core/env_file.py`. |
| 98a48e8e | Duplication | Indian digit grouping existed three times: `report_builder._group_indian`, `report_chart._group_indian`, and inline in `ministry_pack_sheets.indian_number`. All three now use `text_format.group_indian_digits`. The inline version was checked equal on about 28,600 inputs. |
| 91d68140 | Test | `core/env_file` gets a test whose expected values are written by hand. |
| 7e8e76aa | Type annotations | `worker.run_search_index_pass`, `schemas/records.validate_measurement_methods` and the `changed` list in `artisan_merge._recompute_set_keys` are annotated. See L14. |

The 39 deleted symbols:

| Module | Deleted |
|---|---|
| `schemas/common.py` | `ExtraMetadataMixin` |
| `ai_features/providers/rembg_local.py` | `reset_session_cache` |
| `api/routes/tasks.py` | `assert_task_authority`. Superseded by `require_content_admin`, `assert_can_delete` and `has_task_authority`. |
| `core/deps.py` | `assert_admin_or_owner`, an alias of `assert_owner_or_admin`. |
| `services/access.py` | `assert_can_comment`. Its check is inlined in `data_access.add_comment`. |
| `services/ai.py` | `_chat_verb_sync`, `_refine_sync`, `_rate_limited_result`, `_speaker_turns`, `_speaker_count`, `_elevenlabs_fields`, `_deepgram_text` |
| `services/app_settings.py` | `order_violations` |
| `services/artisan_identity.py` | `resolve_pehchan_fields` |
| `services/contact_formats.py` | `validate_email`, `validate_phone` |
| `services/email_outbox.py` | `wants_review_notes` |
| `services/entry_provenance.py` | `provenance_user_ids` |
| `services/geography.py` | `known_states`, `seat_coverage`, `DistrictAnchors.vote_count` |
| `services/identity_ocr.py` | `reset_identity_ocr_settings_cache` |
| `services/market_analysis.py` | `_were`, `_observations` |
| `services/media_naming.py` | `clip_words`, `hyphenate`, `display_stem`, `MARK_CATEGORIES` |
| `services/naming.py` | `session_filename` |
| `services/questionnaire_consent.py` | `record_recording_consent` |
| `services/record_fields.py` | `record_table` |
| `services/records.py` | `relation_filter` |
| `services/standard_values.py` | `gender_labels`, `material_family_codes` |
| `services/text_format.py` | `title_case_rule` |
| `services/two_factor.py` | `clear_failures`. Superseded by `settle_success`. |
| `services/workshop_access.py` | `workshop_assignee_ids` |
| `services/workshop_transcripts.py` | `enqueue_stage_transcriptions_for_stage` |
| `services/custom_sections.py` | `CustomDefinition.sections_for` |

`naming.py`, `media_naming.py` and `standard_values.py` were byte-identical to their documentation-portal copies. The same deletions were made there, and they are still identical.

## Findings, ranked

Severity:

- **High:** wrong behaviour in production now, or a gap that hides such bugs.
- **Medium:** an integrity, authorisation or maintainability risk that needs a decision.
- **Low:** clean-up.

### High

**H1. Fixed (6aa48856): a duplicate pair with a cross-portal match returned 500.**

- **Where:** `app/api/routes/artisan_duplicates.py:265` (`_remote_view`, reached from `get_pair` at :288).
- **Cause:** it called `cp._stored_code(artisan, settings)`. Merge 0d137814 (f-qr-dp, 2026-10-19) removed that helper from `api/routes/cross_portal.py` and replaced it with `cross_portal.stored_aadhaar_code(artisan, cross_portal.aadhaar_key(settings))`, the call `link_artisan` makes at :406.
- **Effect:** opening any `CROSS_PORTAL` pair failed with `AttributeError` once identity matching was enabled.
- **How it was found:** mypy found it (`[attr-defined]`). No test opened such a pair until `tests/test_artisan_duplicates_remote_view.py`.

**H2. Fixed: mypy checks `backend/app` with no errors.**

- **Configuration:** `[tool.mypy]` in `backend/pyproject.toml`, the same in both portals. mypy 2.5.0 targets Python 3.15 on Linux and checks `app`. It starts from the lenient audit settings (`ignore_missing_imports`, `follow_imports = "silent"`) and adds `warn_unused_ignores`, `warn_redundant_casts` and the pydantic plugin. Prisma is skipped (`follow_imports = "skip"`), so the result does not depend on whether the client has been generated. mypy is in the `dev` extra and in `requirements.lock`.
- **Measured:** The audit's ad hoc run (Windows, Python 3.14) reported 439 errors in 138 files. The same run for Linux and Python 3.15 reports 434. With the configuration and before any fix: 386 errors in 125 files, and 378 with the pydantic plugin, which removes only the `Settings()` environment fields and two str-to-datetime coercions. After: 0 errors in 504 source files.
- **Left out, typed after their owners land** (`ignore_errors`): `app.api.routes.data_browser`, `app.api.routes.data_explorer`, `app.services.data_explorer` and its modules, `app.services.craft_master`, `app.services.field_voices.gone` and `app.services.transcript_pipeline`. These are the files the data-tree rewrite and the data explorer work own.
- **How the errors were fixed:** with annotations, narrowing and precise return types, not with `Any` or casts. `gather_reads` has overloads in the same way as `asyncio.gather`, so each of up to eleven reads keeps its own type. The shared questionnaire, transcription, data report and field voices packages were fixed once and synced, and their manifests were regenerated.
- **`# type: ignore` left:** FastAPI's injected `request: Request = None` parameters keep `[assignment]`, because FastAPI refuses `Request | None` at route registration. Every other suppressed error was fixed where it arises.
- **Bugs found by the type check:** a Sanctioned Amount of `Infinity` or `NaN` failed the whole sanction order upload with a 500; it is now refused as an amount that cannot be read. The scale self-check crashed instead of reporting a failed keyset check when a cursor did not round-trip.

### Medium

**M1. Fixed on `fix/backend-rules`: cost guards failed open on a database error.**

- **Where it was:** `services/dictation_cap.py` (`reserve`) logged a failed upsert or `update_many` and returned `None`, and the dictation went ahead uncounted. `ai_verb_cap.spend` swallowed its failure the same way, after the layer was already written. A failed allowance read was an unhandled 500.
- **Fix:** both allowances fail closed (`docs/INVARIANTS.md` 15). A read or write that fails raises `CapUnavailable`; `api/cost_cap_http.py` answers it as a 429 with `retryAfterSeconds` and `Retry-After`, the shape the rate limiter already sends, so the web shows the sentence and Android treats it as a short wait rather than a spent allowance or an unconfigured service. Dictation reserves before the provider call. An AI verb opens its count row before the provider call and records the run before the layer is written. A requested summary job is held while its requester's allowance cannot be read.
- **Left as is, each in the safe direction:** a failed `dictation_cap.refund` over-counts by one; a refused verb run whose count cannot be written keeps its own refusal; a summary job that already ran does not fail over a lost count, because a retry would pay the provider again.
- **Out of scope:** `transcript_store.record_spend` (:264) is the monthly spend ledger written after a transcription has run, not one of the two allowances, and is unchanged. Making it raise would re-run paid work on retry.

**M2. Open: the Aadhaar masking path is dead, but the permission documents describe it as live.**

- **Where:** `api/routes/artisans.py:217` (`_mask_artisan_identity`) is never called. `_may_read_full_aadhaar` (:207) is called only by `tests/test_directorate_tiers.py:278,283`. `docs/PERMISSIONS.md:575,735` and `docs/SECURITY.md:1180` present it as the gate for unmasked Aadhaar reads.
- **Why there is no leak:** `aadhaar_fingerprint.LEGACY_COLUMN_PRESENT` is `False`, so no number is stored to leak. The gate is moot.
- **Recommendation:** delete the helper, its test rows and the document rows in one change. It was left alone here because it changes a security document and a test.

**M3. Open: oversized units.**

| Measure | Budget | Over budget |
|---|---|---|
| File | 400 lines | 135 of 503 files; 29 are over 1,000 |
| Function | 40 lines | 588 functions; 83 are over 100 and 14 over 200 |
| Positional parameters | 5 | 124 functions, mostly FastAPI list routes with query parameters |
| Nesting | 3 | 162 functions. `elif` chains inflate this count. |

Largest files:

| Lines | File |
|---|---|
| 3,813 | `services/stage_definitions.py` |
| 3,724 | `api/routes/data_browser.py` |
| 3,123 | `services/design_workshops.py` |
| 2,922 | `api/routes/design_workshops.py` |
| 1,939 | `services/ai.py` |
| 1,911 | `services/report_builder.py` |

Longest functions:

| Lines | Function |
|---|---|
| 464 | `design_workshops.save_stage` (`services/design_workshops.py:1756`) |
| 417 | `export.dataset_manifest` (`api/routes/export.py:137`) |
| 354 | `data_browser._report_records` (:2272) |
| 243 | `data_explorer/filters.facets` (:1010) |
| 240 | `stage_schema.validate_registry` (:705) |
| 239 | `sanction_orders.create_from_sanction` (:474) |
| 235 | `workshop_inference.run_ladder` (:219) |

Splitting these is refactoring work for its own lane.

**M4. Partly fixed on `fix/android-findings`: about 7,500 lines were copied between the portals with nothing keeping them equal.**

- **Fixed (6c5fe8d0):** `shared/backend-common.sha256` pins the 78 backend files that are now the same in both portals (15 near-identical ones converged first), with `scripts/sync_common.py --check`. Left out: `services/craft_master.py` (the performance lane is changing it), the data explorer, `backend/tests`, and files another manifest already pins.

- **Identical copies:** 55 files exist byte-identically in both portals, outside every `shared/*.sha256` manifest (7,524 lines). The largest:
  - `services/craft_master.py` (934 lines)
  - `services/naming.py` (658)
  - `services/media_naming.py` (535)
  - `services/standard_values.py` (365)
  - `scripts/map_crafts.py` (310)
  - `core/validation_errors.py` (242)
  - `services/cross_portal.py` (237)
  - `services/aadhaar_fingerprint.py` (232)
- **Drifting copies:** 43 more files are at least 90% similar and have already drifted. Examples:
  - `routes/map_points.py`
  - `services/managed_secrets.py`
  - `services/report_schedules.py`
  - `schemas/records.py`
  - `services/s3.py`
  - `services/credential_links.py`
  - `services/oidc_sign_in.py`
  - `services/search_query.py`
- **Recommendation:** pin the identical files in a manifest with a parity test, as `shared/questionnaire.sha256` does. Reconcile the near-identical ones first; the portals are due to merge.

**M5. Open: unbounded queries.**

- **Scale:** 398 `find_many` calls have no `take`. 24 have neither `where` nor `take`.
- **On request paths:** they are mostly small reference tables:
  - `routes/craft_categories.py:126`
  - `routes/questionnaire.py:903`, `:904`, `:1263` (all questions and sections)
  - `routes/workshop_types.py:161`, `:182`
- **Tables that grow:**
  - `services/workshop_inference.py:229` reads every workshop.
  - `services/sanction_orders.py:1125` reads every sanction order.
  - `services/weekly_digest.py:133` reads every inspector.

- **Checked on `fix/backend-rules` against documentation-portal's two:** this portal has no merge-candidate list. Its feedback list was already paged on the server (200 rows by default, `X-Total-Count` and `X-Truncated`), but the web and Android lists read only the first page; both now say "Showing N of M." and offer Show more until the last row, and `X-Total-Count` is exposed to the browser.

**M6. Fixed on `fix/backend-findings`: a recording held for consent was never released.**

- **The hold:** `services/questionnaire_transcription.enqueue` (:66) sets `transcriptStatus` to `AWAITING_CONSENT` or `REFUSED_CONSENT` when the consent gate does not allow sending.
- **The missing release:** nothing in this portal calls `requeue_held` (:104), which re-queues those recordings. The artisan consent route `POST /api/artisans/{artisan_id}/consent` (`routes/artisans.py:698`) records the consent and stops. No worker sweeps the held statuses either.
- **Documentation-portal by contrast:** its artisan form records consent through `questionnaire_v2.artisan_consent_post`, which calls `requeue_held` (:551). The two routes in its `recording_consent.py` (:58, :89) call it too, although no client uses them.
- **Effect:** a recording held before consent was given stays held after it is given, until someone transcribes it by hand.
- **Per-recording consent has no writer either:** `questionnaire_consent.verdict_details` (:89) and `dictation_consent` (:518) read recording-level consent, but nothing writes it for transcription. The one writer, `questionnaire_consent.record_recording_consent`, had no caller and was deleted in ddfb0f29. A fix that adds per-recording consent can restore it from that commit's parent.
- **Fix:** when `POST /api/artisans/{artisan_id}/consent` records a grant, it now calls `questionnaire_transcription.requeue_held` for that artisan, as documentation-portal's consent route does. `enqueue` checks the consent gate again, so a recording that some other refusal still holds stays held. `tests/test_artisan_consent_requeues_held.py` fails without the call.
- **Fixed on `fix/backend-rules`:** a recording held because its design workshop had not consented is now released when the workshop consents. `requeue_held` also selects by design workshop, through the recording's interview, which is the link the consent gate reads. `POST /api/design-workshops/{workshop_id}/dictation-consent` calls it on a grant, and also re-queues the workshop's own audio (stage-attached or tagged) that the workshop's refusal had failed or cancelled with `gate_refusal(REFUSED, MEDIA)`, through `workshop_transcripts.requeue_consent_refused`. Both paths re-run the consent check, so a recording another refusal holds stays held. `tests/test_workshop_consent_requeues_held.py` fails without the calls.

### Low

**L1. Open: dead code in files this lane may not edit.**

These names have no reference in either portal, but they sit in manifest-pinned shared files or in `data_browser.py`, which the performance lane owns. Removing them needs one byte-identical change in both portals plus a regenerated manifest.

| Location | Dead names |
|---|---|
| `questionnaire/errors.py` | `raise_http`, `QuestionnaireError` |
| `questionnaire/live.py` | `is_live` |
| `questionnaire/titles.py` | `preview_title` |
| `questionnaire/csv_cells.py` | `writerows` |
| `transcription/consent.py` | `ConsentGate` |
| `transcription/contract.py` | `SttProvider` |
| `transcription/languages.py` | `is_confirmed` |
| `transcript_pipeline.py` | `speaker_color` |
| `data_explorer/filters.py` | `record_status_where` |
| `data_explorer/zipstream.py` | `zip_bytes` |
| `data_browser.py` | `_visible_only` (:380), `_split_leaf` (:411), `_artisan_names` (:582), `_workbook_sheets` (:3645) |

`questionnaire/shims_fr.py` (`matching_session`, `attach_to_session`, `create_interview_shim`) is unused here by design. Documentation-portal calls it.

**L2. Open: duplicated helpers inside this portal.**

21 groups of AST-identical function bodies, 184 duplicate lines. The ones worth a shared home:

| Lines | Duplicated helper |
|---|---|
| 28 | `annual_plan_xlsx._report_unrecognised_columns` (:551) and `sanction_orders_xlsx._report_unrecognised_columns` (:442) |
| 21 | `annual_plan_xlsx._help_sheet` (:946) and `sanction_orders_xlsx._help_sheet` (:716) |
| 14 | `annual_plan_xlsx._header` (:826) and `artisan_xlsx._header` (:747) |
| 10 | `_as_bool` in `ai_features/settings.py:192` and `identity_ocr.py:70` |
| 10 | `coerce_kind` in `questionnaire/kinds.py:57` and `services/questionnaire_kinds.py:30` |
| 8 | `parse_hhmm` in `app_settings.py:132` and `transcription/schedule.py:28` |
| 8 | `_iso` in `transcript_insights.py:510` and `transcript_pipeline.py:587` |
| 5 | `_workshop_or_404` in `design_workshop_inspections.py:51` and `design_workshop_viewers.py:18` |

The xlsx helpers read module constants with the same names but different values, so they need a parameter, not just an import.

**L3. Open: Content-Disposition is built by hand.**

- **Where:** `routes/artisan_cards.py:150`, `routes/data_browser.py:2114`, `routes/ministry_dashboard.py:360` and `services/xlsx_report.py:22` write `attachment; filename="..."` themselves.
- **The helper they skip:** `naming.content_disposition` (`naming.py:634`), which also sends `filename*=UTF-8''`.
- **Impact today:** none. The names come from the `naming` helpers and are ASCII.

**L4. Open: broad exception handlers.**

| Measure | Count |
|---|---|
| Broad handlers (`Exception`, `BaseException` or bare) in `app/` | 334 |
| Of those, handlers that do not re-raise | 286 |
| Of those, handlers that also do not log | 76 |
| Handlers that swallow an error around a database or S3 write | 30 |

- **The 30 around writes:** all but one log a warning. The exception is `services/datareport/bundles.py:51`, a pinned file, which swallows a failed stamp update silently.
- **Highest-risk write paths:**
  - the cost guards in M1
  - `routes/design_workshop_approvals._store_report` (:284)
  - `design_workshops._keep_dictation` (`routes/design_workshops.py:754`)
  - `design_workshop_review_aids.capture_round_snapshot` (:314)
  - `media_queue._finalize_failed_clip` (:996)
  - `notifications.notify` (:122)
  - `password_reset.request_password_reset` (:95)
- **Why they matter:** in each, the request succeeds while the write it implies may not have happened.

**L5. Open: database calls inside loops.**

- **Scale:** 249 awaited database operations run inside loops in `app/`, 110 of them reads. Most are writes in imports and backfills.
- **On request paths:**
  - `routes/design_workshops.py:1760`, `:1767`: `_layer_root_verdict` makes one query per hop of a layer chain.
  - `routes/answer_drafts.py:264`: one `find_unique` per draft inside the transaction.
  - `routes/tools.py:454` and `routes/datasets.py:355`: one query per model type, a fixed set.
- **Result:** no per-row N+1 was found on a list endpoint.

**L6. Open: bare `asyncio.gather` calls.**

- **Scale:** 11 call sites outside `services/concurrency.gather_reads`.
- **All bounded:**
  - Fixed arity: `routes/design_workshops.py:927`, `:946`, `routes/search.py:381`, `dictation_cap.py:102`, `report_delivery.py:197`.
  - A semaphore: `routes/tasks.py:394`, `data_explorer/walk.py:193`.
  - A cap: `datareport/sheets/extras_peer.py:111`, slice `PEER_MAX` plus a gate.
  - The claimed queue batch: `media_queue.py:1082`.
  - About ten recovery codes: `two_factor.py:433`, `:441`.
- **Recommendation:** send data-dependent fan-out through `gather_reads`, for one way of doing it.

**L7. Open: `has_rank` and `is_admin` appear in several places.**

- **One definition:** `core/deps.py:66`, `:70`.
- **Delegating wrappers, not copies:**
  - `questionnaire/ports.py:51`, `:55` and `services/questionnaire_ports.py:34`, `:40` are the port through which the shared questionnaire package reaches this portal.
  - `services/transcript_portal.py:16` wraps `deps.is_admin`.
- **Across portals:** the bodies equal documentation-portal's `core/roles.py:41`, `:45`. `ROLE_RANK` differs by design: this portal has DESIGNER, INSPECTOR, ASSISTANT_DIRECTOR, REGIONAL_DIRECTOR and MINISTRY_ADMIN.
- **Result:** no consolidation needed.

**L8. Open: the environment is read outside `core/config.py`.**

- **Files that read it directly (8, before the fixes):**
  - `ai_features/settings.py`
  - `ai_features/providers/rembg_local.py`, which sets `U2NET_HOME`
  - `datareport/jobs.py`
  - `identity_ocr.py`
  - `paid_ai_allowance.py`
  - `report_map.py`
  - `report_pdf.py`
  - `transcription/workdir.py`
- **After b2ce1652:** two of these go through `core/env_file.py`.
- **Remaining issue:** `env_file.env_file_candidates` still tries `Path(".env")`, relative to the working directory. The house rule is to resolve paths from a known root. Changing it would change which file a script run from elsewhere reads, so it is report-only.

**L9. Open: `requires-python` lags the runtime.**

- `backend/pyproject.toml:5` says `>=3.14`.
- Everything else is on 3.15:
  - the Dockerfile (`PYTHON_VERSION=3.15.3`)
  - the box (`BOX_PYTHON_VERSION` 3.15.3)
  - 19 CI Python setups
  - `requirements.lock`, compiled with 3.15
  - ruff's `target-version = "py315"`
- **Exception:** `trace-models-denoise-check`, `trace-models-export`, `trace-models-reference` and `trace-ort-android` pin 3.14 because of onnxruntime's ceiling.
- **Today:** the code still compiles on 3.14.7.
- **Recommendation:** raise the floor to `>=3.15` when the trace-models jobs can move.

**L10. Open: `scripts/` is not linted.**

- **Scale:** the top-level `scripts/` is outside CI ruff. With the backend config it has 71 findings:
  - B023, a closure over a loop variable: 10
  - UP031: 15
  - BLE001: 7
  - PLW1510, `subprocess.run` without `check`: 7
- **Where they concentrate:** most are in `scripts/trace_models` and `scripts/tools/trace_engine_*`, which belong to the trace lane.

**L11. Open: interpolated SQL (no injection found).**

- **Scale:** ruff S608 flags 115 places. 36 are in the shared `questionnaire/filters.py`.
- **Sample checked:** interpolated identifiers come from allowlists, and values are bound as `$n`:
  - `filters.py:356` (`RECORDING_SORTS[order]`)
  - `bindings.py:76`, `:153`, `:185` (fixed literals)
  - `artisan_duplicates.py:238` (`int(...)` limits)
- **Result:** no injection found.

**L12. Open: route authorisation is only partly proven.**

- **Routes with no user dependency:** 16 of 656. All are public or token-based by design:
  - login, logout, set-password, forgot-password and the 2FA verify (challenge token)
  - report-share and report-delivery tokens, and unsubscribe tokens
  - the dataset token mint, which authenticates in its body
  - `public/census`, the APK download and the consent notice
- **Mutating routes that depend only on `get_current_user`:** 161. 66 of them call no recognisable guard in the handler.
- **That count is inflated.** The scan reads only `Depends(...)` in the signature. The 30 `questionnaire_v2` routes declare their gate as `dependencies=V2` and are counted as unguarded.
- **Handlers read by hand, each with its guard:**

| Handler | Guard |
|---|---|
| `answer_drafts.accept_section` (:216), `dismiss_section` (:307) | `_editable_interview(interview_id, current_user)` |
| `data_access.grant_access` (:216) | Grants only from the caller's own data: the grantor is the caller. |
| `data_access.update_comment` (:413) | Author only. |
| `notifications.mark_one_read` (:108) | The query is filtered on `userId = current_user.id`. |
| `design_workshops.expand_ai_layer` (:1952) | `_verb_gate(workshop_id, current_user, ...)` |
| `design_workshops.generate_report` (:2453), `record_device_export` (:2532) | `load_workshop_or_404(workshop_id, current_user)` |
| `design_workshop_access.mint_grant`, `revoke_grant` | Checked inside `design_workshop_grants`. |
| `media.delete_staged_object` (:1102) | Accepts only keys under the caller's own `media/<userId>/` prefix. |

- **Recommendation:** add a route-to-guard table test so this stays provable.

**L13. Open: thin tests on critical modules.**

These are the test files that import each module. HTTP-level tests add to this.

| Module | Test files | Module lines |
|---|---|---|
| `services/password_reset` | 1 | 100 |
| `routes/data_access` | 1 | 456 |
| `services/two_factor` | 4 | 896 |
| `services/cross_portal_peer` | 2 | 90 |
| `services/oidc_sign_in` | 2 | 408 |
| `services/user_ai_keys` | 2 | 238 |

Before this branch, no test opened a cross-portal duplicate pair (H1).

**L14. Open: type annotations.**

- **Public functions missing an annotation, before the fixes:**
  - `main.lifespan` (:83): no return annotation.
  - `schemas/records.validate_measurement_methods` (:267): fixed.
  - `services/ai_providers.post_gemini` (:333): `post` is untyped.
  - `worker.run_search_index_pass` (:49): fixed.
  - The `text` helper nested in `ministry_pack_pdf` (:52): `color` is untyped.
- **Locals mypy cannot type:**
  - `artisan_merge._recompute_set_keys` (:783): fixed.
  - `rich_text.py` (:198, :266): `marks`.
  - `transcript_pipeline.py` (:567): pinned.
- **Fixed** in 7e8e76aa. The rest need a decision about the type, for example the `post` callable's signature.

**L15. Fixed on `fix/backend-rules`: comment reads had no documented rule.**

- **The rule now:** `GET /api/data-access/comments` takes exactly the record's own read rule, recorded in `docs/PERMISSIONS.md` beside the delete table. Every signed-in account reads the eight record types comments attach to, so their comments stay open to every signed-in account.
- **The one gap closed:** an interview's own read refuses a deleted interview, while its comments still listed. `list_comments` now reads an interview through the same loader (`records.require_live_record`). `tests/test_comment_reads_follow_the_record.py` fails without it.

**L16. Open: routes that no client calls.**

- **Method:** each route's last literal path segment was searched for in the web client, the Android app, `scripts/`, the backend tests and the other portal. Each route below was then confirmed by a search for its full path. A URL built from a template can hide a caller, so this is a lower bound.
- **Routes with no caller in either portal:**

| Route | Where |
|---|---|
| `GET /api/craft-codes/questions` | `routes/craft_codes.py:41` |
| `GET /api/export/workshops.csv` | `routes/export.py:619` |
| `GET /api/questionnaire/artisans/{artisan_id}/consolidated.csv` | `routes/questionnaire.py:1425` |
| `GET /api/reference/standard-values` | `routes/reference.py:24` |

- **Not dead:** `GET /api/cross-portal/peer/field-voices/images` has no caller here because KalaVigyan calls it.
- **Why it is open:** removing a route changes the API, so it is report-only.

### Checked and clean

- **Unused modules:** none. Every module under `app/` that nothing imports is one of three things: a file of the shared questionnaire package that documentation-portal imports (`questionnaire/merge.py`), a `datareport/sheets` module that `sheets/__init__.load` imports through `pkgutil`, or a `python -m` entry point (`scale/selfcheck`, `scripts/refresh_field_voices`, `scripts/sync_craft_master`).
- **Secrets:** the required secrets in `Settings` have no defaults; `DATABASE_URL`, `JWT_SECRET`, the AWS keys and `MASTER_ADMIN_EMAIL` must come from the environment. No secret value appears in code.
- **Naming:**
  - Generated file names go through `naming.py` and `media_naming.py`.
  - The only file names built inline are internal resource paths, which the convention exempts:
    - `datareport/i18n.py:20`, `datareport/schema.py:138`, `datareport/sheets/core_bank.py:39`, `datareport/jobs.py:70`
    - `report_map.py:162`
    - docx embedding parts in `report_docx.py:987`
- **CI lint:** ruff on `backend/` reports zero findings, and CI enforces it.

## Not changed here, and why

- **Out of bounds for this lane:**
  - manifest-pinned shared files (`shared/*.sha256`)
  - `data_browser.py` and the data explorer, owned by the performance lane
  - the trace engine
  - workflows
- **Behaviour changes and security-document edits:** M1, M2, L3 and L15. M6 was fixed afterwards on `fix/backend-findings`.
- **Refactors too large for a quality pass:** M4 and M5.
- **REPO_FACTS.md:** it is stale after this branch adds `docs/quality/backend.md`, `app/core/env_file.py` and two test files. The coordinator regenerates it.
