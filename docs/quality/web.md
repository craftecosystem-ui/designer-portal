# Web client quality audit (designer-portal `frontend/`)

A dated snapshot of 2026-12-12, taken on `integration/release-dr` at `ff4bccd8`. Line numbers are
those of that tree. The same audit of documentation-portal is in its own `docs/quality/web.md`;
findings that span both portals are written into both.

Yardstick: `engineering-practices` and `frontend-practices` (science-behind-craft), and this repo's
`field-repo-frontend` (including its trap index, §17), `motion`, `gsap` and `naming` skills.

Out of scope for fixes, and reported only: the trace engine (`lib/trace*`, `lib/engine*`), the
data explorer (`components/dataExplorer`, `lib/dataExplorer`, `components/data`, `app/(protected)/data`),
the trace screens (`components/sketches/upload`), every file pinned in a `shared/*.sha256`
manifest (the questionnaire, transcript and field voices trees are byte-identical in both portals),
and anything a Design fidelity screenshot would show.

## How it was measured

| Check | Command or method | Result |
|---|---|---|
| Types | `npx tsc --noEmit` | clean |
| Lint | `npx eslint . --report-unused-disable-directives` | 0 errors, 0 warnings, no stale disables |
| Unused imports and locals | `npx tsc --noEmit --noUnusedLocals --noUnusedParameters --incremental false` | 62 hits (12 of them in `e2e/`); 40 outside the excluded paths |
| Dead exports | TypeScript language service `findReferences` on every export, then a whole-repo word search (backend, Android, `shared/`, docs, scripts) | 246 exports with no TypeScript reference; 75 of them named nowhere else in the repo |
| Dead files | module graph over every static `import`, `export from`, `import()` and `new URL()` | 16 modules no production code imports |
| Effects and leaks | AST scan of every `useEffect`/`useLayoutEffect` that adds a listener, timer, observer, worker or object URL without returning a cleanup; per-file add/remove balance | 2 hits, both safe (P-1) |
| Accessibility | AST scan for `<img>` without `alt`, unnamed inputs and buttons, clickable non-interactive elements, overlays without a role | see M-8, M-9 |
| Tokens and motion | searches for the §17 traps, hex literals, raw neutrals, arbitrary z-index, framer `useReducedMotion`, inline transitions | see H-2, L-17 to L-19 |
| Copy | search for copy that admits an unbuilt feature | none |
| Cross-portal | every path under `frontend/` present in both portals, compared ignoring line endings | 632 shared paths, 364 identical, 268 diverged |

## Findings, ranked

Severity: **High** is a user-visible defect or a cost paid on many routes. **Medium** is a gap with
a concrete consequence (an accessibility gap on a live control, merge cost, a rule the skills call
non-negotiable). **Low** is hygiene.

| # | Severity | Where | Finding | Status |
|---|---|---|---|---|
| H-1 | High | `lib/naming.ts:1` | `any-ascii` (its table, `block.js`, is 546 KB unminified) is imported statically by `lib/naming.ts`, which 27 modules import to name downloads. The transliteration table therefore ships in the script of every route that names a file, though only a few names ever contain non-ASCII text. | Open. Moving it behind `import()` changes `naming.ts` from synchronous to asynchronous for every caller, and a lazily fetched chunk must follow the offline rule of `deferredTool` (field-repo-frontend §17, Forms). Names must stay byte-identical to the backend and Android vectors. |
| H-2 | High | `components/settings/MyAiKeysPanel.tsx:75`, `:83`; `components/dataExplorer/PreviewDialog.tsx:1077`; `components/dataExplorer/WorkshopOverview.tsx:244` | `bg-surface-100` and `bg-surface-200` do not compile: `tailwind.config.ts:149` defines `surface` at `50` only (trap index §17, first line). The "Not set" and "Untested" key chips render without a fill, and the two data explorer progress bars have no visible track. The class that exists is `bg-field-100` / `bg-field-200`. | Open. A visual change, so it goes through Design fidelity; the two data explorer lines belong to that lane. |
| M-3 | Medium | 268 paths in both portals | Of the 632 `frontend/` source paths that exist in both portals, 268 have diverged. The largest: `lib/offline.ts` (914 lines differ), `components/forms/ToolForm.tsx` (860), `components/ui/SearchableSelect.tsx` (836), `components/forms/ArtisanForm.tsx` (833), `components/forms/ProductForm.tsx` (749), `lib/media.ts` (660), `components/forms/ProcessForm.tsx` (621), `components/settings/TwoStepVerificationCard.tsx` (588), `components/guide/steps.ts` (539), `components/records/RecordView.tsx` (531), `components/OutboxBanner.tsx` (524), `lib/permissions.ts` (464). Two twins live under different names: `components/sketches/upload/SketchTraceField.tsx` and the documentation-portal's `components/trace/TracePanel.tsx` (1,302 lines differ), and `components/designworkshop/RichTextEditor.tsx` and its `components/richtext/RichTextEditor.tsx` (127 lines). | Open. This is the merge backlog; each pair needs one owner and one shared home before the portals merge. |
| M-4 | Medium | `components/DownloadCsvButton.tsx:30`, `components/RecordCode.tsx:65`, `components/richtext/MarkdownDocument.tsx:15`, `lib/fileDownload.ts:42`, `lib/localMediaDownload.ts:128`, `lib/transcript/api.ts:112`, `components/dataExplorer/useDownloadJob.ts:113` | "Create an anchor, set `download`, click, revoke the object URL" is written seven times, with different revoke delays. `lib/fileDownload.ts` is the natural single home. | Open. `lib/transcript/api.ts` and `useDownloadJob.ts` are hash-pinned or owned elsewhere. |
| M-5 | Medium | `lib/designWorkshopStore.ts` (2,383 lines), `components/designworkshop/FieldInput.tsx` (2,237), `components/designworkshop/RichTextEditor.tsx` (2,124), `components/questionnaire/SessionWorkspace.tsx` (1,952), `lib/media.ts` (1,636), `components/sketches/upload/SketchTraceField.tsx` (1,631), `lib/designWorkshops.ts` (1,512), `lib/offlineReport/builder.ts` (1,494), `app/(protected)/officers/page.tsx` (1,358) | Oversized units. 285 of 538 `.tsx` files exceed the 150-line component budget, 70 exceed 500 lines and 23 exceed 1,000. The pages under `app/(protected)/` hold their forms, fetching and state in one file (`officers`, `users`, `design-workshops`, `sharing` are each over 1,000 lines). | Open. A split is a restructuring with its own review. |
| M-6 | Medium | 48 suppressions in 36 files; most in `components/forms/LocationFields.tsx` (6), `components/designworkshop/FieldInput.tsx` (3) and the list pages under `app/(protected)/` | `eslint-disable-next-line react-hooks/exhaustive-deps` silences a dependency the rule asked for. Many are the documented "read a late-settling preference or a callback through a ref" pattern (§17, Effects guarded by a ref), but none says which, and a wrong one is a stale-closure bug that no check will report. | Open. Each needs reading against its effect; replacing a suppression with a ref or `useEffectEvent` is a behaviour change to be tested one at a time. |
| M-7 | Medium | `components/designworkshop/StageWorkshopNameField.tsx:54`, `:56` | The component receives `labelId` and `invalid` from `FieldInput.tsx:457` and uses neither. `components/ui/Dropdown.tsx` has no prop for an invalid state, so when the workshop name fails validation the control never sets `aria-invalid`. | Open. Needs an `invalid` prop on `Dropdown`, which changes what a screen reader announces. |
| M-8 | Medium | `app/(protected)/search/page.tsx:274`, `:275`; `components/CollabPanel.tsx:165`; `components/FormControls.tsx:69`; `components/forms/ProcessForm.tsx:244` | Five inputs are named only by their placeholder, which disappears once the person types. | Fixed in `29180645`: an `aria-label` equal to the placeholder, so the accessible name and every role-based locator stay the same. |
| L-9 | Low | `components/hooks/use-image-upload.tsx`, `lib/consolidatedQuestionnaire.ts` | Two modules nothing imports: no production code, no test, no script, no document. | Fixed in `d13541b1`: deleted. |
| L-10 | Low | `components/forms/QuestionnaireCaptureControls.tsx`, `components/questionnaire/WorkshopRecordings.tsx`, `components/records/OpenableRow.tsx`, `components/ui/{Accordion,Badge,input,scroll-area,separator}.tsx` | Modules no production code imports, kept because something outside the code names them: the form contract (`shared/questionnaire-form-contract.json`), the questionnaire hash manifest, the web-imports contract (`shared/questionnaire-web-imports.json`; `components/data/OpenableRow.tsx` is the live copy), and field-repo-frontend §11.2, which lists `input`, `separator` and `scroll-area` as dormant. The last two keep `@radix-ui/react-scroll-area` and `@radix-ui/react-separator` in `package.json`. | Open. Each removal must change the contract or document that names it, and the two Radix packages leave with a lockfile change. |
| L-11 | Low | 75 exports, e.g. `lib/designWorkshops.ts:687` `listDesignWorkshopStages`, `:1230` `listDesignWorkshopExports`; `lib/designWorkshopStore.ts:767` `discardDraft`; `lib/sanctionOrders.ts:211`, `:219`, `:239`; `lib/workshopTypes.ts:25`, `:41`; `lib/aiVerbs.ts:25`, `:66`, `:70`; `app/(protected)/officers/oversight.ts:242` `putWorkshopDesigner` | Exports that no TypeScript file references and that no other file in the repo names. A further 105 are referenced only by specs under `e2e/`, and 2,090 only inside their own file (an `export` that could be dropped). | Open. Several have a twin in documentation-portal that is live; delete them as part of the merge, not one portal at a time. |
| L-12 | Low | 40 sites, e.g. `components/DynamicIslandNav.tsx:11`, `:93`; `components/designworkshop/FieldInput.tsx:81`; `lib/costIntegrity.ts:32` (`linesAdd`); `lib/marketAnalysis.ts:29` (`countOf`); `components/search/SearchFilters.tsx:228` (`toggleType`) | Unused imports, types, locals and private functions. The lint config (`eslint-config-next/core-web-vitals`) carries no unused-variable rule and `tsconfig.json` does not set `noUnusedLocals`, so nothing reports them. | Fixed in `95bff04c` (38 sites), except `StageWorkshopNameField` (M-7), the hash-pinned and data explorer files, and `components/sketches/upload/FramePanel.tsx:361` (`taps`) and `MeasureFromPhotoCard.tsx:321` (`what`), which are trace screens. Turning on `noUnusedLocals` is open: `e2e/` and the trace engine still carry hits. |
| L-13 | Low | `components/questionnaire/InboxList.tsx:164`-`:204`, `:492`, `:517` (10 casts); `lib/designWorkshopStore.ts:261`, `:297`, `:302`; `components/designworkshop/SketchRectifyField.tsx:219`, `:220`, `:405`; `components/designworkshop/report/StageDocumentPreview.tsx:276`, `:278`; `components/FormControls.tsx:166` | 37 `as unknown as` casts outside the trace engine; no explicit `any`. `InboxList` casts one row type into five; a discriminated union on `section` would let the compiler narrow instead. | Open. `InboxList` is hash-pinned; the others need type changes in the store and report builders. |
| L-14 | Low | `components/Markdown.tsx:3`, `components/transcript/TranscriptMarkdown.tsx:3`, `components/ui/calendar.tsx:5` | `react-markdown` with `remark-gfm`, and `react-day-picker`, are imported statically, so they load with `app/(protected)/media/page.tsx`, the task cards, the AI layers panel and every form with a date field. `three` (via `components/media/ModelViewer.tsx`) and `gsap` are already dynamic. | Open. A lazy boundary must follow the offline `deferredTool` rule. |
| L-15 | Low | 553 modules carry `"use client"`; 101 of 104 pages | About 49 client modules use no hook, handler or browser API (for example `components/DashboardCard.tsx`, `components/Markdown.tsx`, `components/RowActions.tsx`, `components/designers/DesignerProfileView.tsx`, `components/analytics/WorkshopAnalyticsReport.tsx`, and the thin route files `app/(protected)/products/[id]/page.tsx`, `tools/[id]/page.tsx`, `workshops/[id]/page.tsx`). Most are only imported from client trees, where the directive changes nothing. | Open. Worth doing only where a server component removes a client import from a route. |
| L-16 | Low | `app/e2e-fault/page.tsx`, `app/(protected)/e2e-shell-fault/page.tsx` | Test-only routes ship in production. They render "not found" unless `localStorage` holds the fault key. | Open. |
| L-17 | Low | 118 hex literals in 31 `.tsx` files outside the hero, most in `components/dataExplorer/PreviewDialog.tsx` (16), `components/designworkshop/WorkshopCodeSheet.tsx` (12), `components/designworkshop/report/ReportSheet.tsx` (7) | Colours outside the token ladders. Print, QR and report surfaces must be literal; the on-screen ones should use tokens. | Open; not reviewed one by one. |
| L-18 | Low | `app/(protected)/tools/[id]/edit/page.tsx:35` | `text-neutral-600` is a hardcoded neutral (non-negotiable 2); it does not invert in the dark theme. | Open (visual). |
| L-19 | Low | `components/dataExplorer/SelectionBar.tsx:75`, `:93` (`z-[60]`); `components/transcript/TimelineMarks.tsx:62` (`z-[1]`) | Arbitrary z-index values outside the §6.4 ladder. | Open; both files are owned or hash-pinned. |
| L-20 | Low | `components/ui/AnchoredPopover.tsx:35`, `components/hero/useHeroMotion.ts:14` | Both call framer's `useReducedMotion()`, which sees only the OS setting. Both OR it with the app's Settings switch, so the preference is honoured; they are the only two places that do it by hand instead of through `useAppReducedMotion()`. | Open (consolidation only). |
| P-1 | Pass | `app/(protected)/crafts/page.tsx:254`, `components/questionnaire/ArtisanQuestionnaireRecord.tsx:78` | No effect acquires a listener, interval, observer, worker or object URL without releasing it. The two `requestAnimationFrame` calls above return no cleanup and need none: each schedules one null-safe scroll. Adding `cancelAnimationFrame` to the crafts one would break it, because the same effect calls `router.replace`, the re-run is blocked by its ref guard, and the cleanup would cancel the scroll (§17, Effects guarded by a ref). Module-level listeners in `components/questionnaire/useSessionQueue.ts:151` and `lib/media.ts:897` are registered once per page by design. | No change. |
| P-2 | Pass | whole tree | No copy admits an unbuilt feature. The "isn't available right now" strings describe a runtime outage and say what to do. | — |

## What this branch fixes

Each category is one commit on `quality/web`, behaviour-preserving and checked with `tsc --noEmit`
and `eslint .`:

1. `95bff04c`: unused imports, types, locals and private functions (L-12);
2. `d13541b1`: modules nothing references (L-9);
3. `29180645`: accessible names on placeholder-only inputs (M-8).

No missing effect cleanup was found (P-1), so there is no cleanup commit. Type tightening (L-13)
touches hash-pinned or store-wide types and is left open.

## How this document is kept true

This is a dated snapshot. Its line numbers are those of `ff4bccd8` and are not re-pinned. When a
finding is closed, change its Status cell to say so, with the commit. Re-run the checks in "How it
was measured" before quoting a count from here; the counts change with every merge. When the two
portals merge, the cross-portal rows (H-1, H-2, M-3, M-4) move to the merged repo's audit.
