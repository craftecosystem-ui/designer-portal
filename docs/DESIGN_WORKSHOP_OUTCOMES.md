# Design workshop outcomes

What came of a design workshop 3, 6 and 12 months after it closed: whether a prototype was adopted,
what was made and sold, the exhibitions and fairs it reached, and what the artisans earn now. Web at
`/design-workshops/[id]/outcomes`, Android at `Screen.DesignWorkshopOutcomes`, and six tiles on the
Ministry dashboard (web only).

## Where it lives

| Piece | File |
|---|---|
| Tables | `DwOutcomeFollowUp`, `DwOutcomePrototype`, `DwOutcomeEvent`, `DwOutcomeIncome` in `backend/prisma/schema.prisma` |
| Read, save, who may record, photo filing | `backend/app/services/dw_outcomes.py` |
| Close date, follow-up rows, reminders, the daily pass | `backend/app/services/dw_outcome_schedule.py` |
| Ministry tiles | `backend/app/services/dw_outcome_tiles.py`, `GET /ministry-dashboard/outcomes` |
| Routes | `backend/app/api/routes/dw_outcomes.py` |
| Bodies | `backend/app/schemas/dw_outcomes.py` |
| Web | `frontend/components/outcomes/`, `frontend/lib/outcomes.ts`, `frontend/app/(protected)/ministry-dashboard/OutcomeTiles.tsx` |
| Android | `ui/designworkshop/OutcomesScreen.kt`, `data/DwOutcomesApi.kt` |
| Data report | `dwOutcomes`, `dwOutcomePrototypes`, `dwOutcomeEvents`, `dwOutcomeIncomes` in `backend/app/services/datareport/tables.py` |

## Routes

| Method and path | What it does |
|---|---|
| `GET /design-workshops/{id}/outcomes` | The three follow-ups, the stage 22 rows ("Recorded in the report"), the stage 13 prototypes and the stage 3 artisans to pick from, and whether the caller may record |
| `PUT /design-workshops/{id}/outcomes/{checkpoint}` | Saves one follow-up as `RECORDED` or `UNREACHABLE`; 409 when `version` is stale |
| `POST /design-workshops/{id}/outcomes/{checkpoint}/photos` | Files photos the caller uploaded under the follow-up |
| `GET /ministry-dashboard/outcomes` | The tiles, scoped like `/ministry-dashboard/summary`, with its `scopeLabel` |
| `GET /ministry-dashboard/design-workshops?attention=outcomes…` | The register filtered to the workshops behind a tile (see Tiles) |

## Rules

- **Close date.** `DesignWorkshop.endDate`, else the stage 19 `closing.closingDate`. The same anchor
  as `stage_assist.follow_up_plan`, and the same month arithmetic (`stage_assist.add_months`).
- **Follow-ups.** `MONTH_3`, `MONTH_6` and `MONTH_12`, due on the close date plus 3, 6 and 12 calendar
  months. They are created by the daily pass and again whenever the page is opened. While a follow-up
  is `DUE` and has not been reminded, a changed close date moves its due date.
- **Who records.** The creator, the workshop's designers (viewer grants) and content admins, through
  `load_workshop_or_404(for_edit=True, allow_when_frozen=True)`: an approved or handed-on report does
  not stop it, a supervisory post holder and a deleted workshop do. Officers with oversight read.
- **Figures are cumulative** (owner's decision, 2026-12-22). Units made, orders and order value are
  totals since the workshop closed, so a later follow-up restates and extends an earlier one, and
  the form labels say "since the workshop". Nothing adds checkpoints together. A follow-up that has
  never been saved opens filled from the latest earlier recorded one, except for its events.
- **Events are recorded once, in the follow-up where they were first entered.** A later follow-up's
  form starts with no events and lists the earlier ones read-only under "Recorded at {label}", with
  Edit to open that follow-up. A correction is made there, so an event never has two rows.
- **Dates are IST.** Today, due, overdue and the reminder day are all taken in IST
  (`dw_outcome_schedule.ist_day`, web `istToday`, Android `LocalDate.now(Naming.IST)`).
- **Someone else saved first.** A save with a stale `version` gets a 409. Both clients keep what was
  typed and offer "Load the saved version" (replaces the form with the server's copy) or "Save mine
  over it" (reads the current version and saves the form again). The editor is keyed on the
  follow-up id, so a reload never resets it.
- **Photos.** An approved workshop refuses `designWorkshopId` on `/media/complete`, so a client
  uploads with `linkedRecordType "dwOutcome"` and the follow-up id only, then calls the photos route,
  which checks the caller uploaded each file and stamps `designWorkshopId`.

## Reminders

The queue worker calls `dw_outcome_schedule.maybe_run` on every drain. It runs once a day after
09:00 IST, and an hour later after a failure.

- The first reminder goes on the due date, the second 14 days after the first, and none once the
  follow-up is `RECORDED` or `UNREACHABLE`. `reminder_owed` holds the rule.
- **No reminder for a follow-up that fell due more than 28 days before the pass first saw it.**
  Without this, the first pass after release would mail every designer of every workshop that closed
  in past years. Those follow-ups still show on the page and count as overdue on the tiles.
- Each reminder is claimed by a conditional update on `reminderCount` before anything is sent, so two
  passes cannot send the same one. Every designer gets a `Notification` and an `OUTCOME_DUE` e-mail,
  which honours the "Workshop updates" e-mail switch in Settings.
- **Deviation from the specification.** It asked for `dedupeKey "outcome:<followUpId>:<reminderCount>"`.
  `EmailMessage.dedupeKey` is unique, so that key could exist for one designer only, and
  `email_outbox.enqueue` takes no key on this base. The claim above is the guard. If a key is added,
  it needs the recipient: `outcome:<followUpId>:<reminderCount>:<userId>`.

## Tiles

Each workshop counts once, through its latest recorded follow-up, except for events: every event
row on any recorded follow-up of the workshop counts, and rows that match on kind, name (ignoring
case and spacing) and start date count once. An event recorded at 3 months still counts after a
6-month record that leaves it out. Because events are no longer carried forward, the same event
appears twice only if someone types it again at a later follow-up with a different name or date;
closing that would need an event identity column that links a row to the one it corrects.

The tiles show the server's scope label. Each tile filters the register below it through
`attention`:

| Tile | `attention` | Workshops listed |
|---|---|---|
| Adoption | `outcomesAdopted` | Latest record says a prototype was adopted |
| Units made | `outcomesUnits` | Latest record has units made |
| Orders | `outcomesOrders` | Latest record has an order count or value |
| Exhibitions and fairs | `outcomesEvents` | Any recorded follow-up has an event |
| Income change | `outcomesIncome` | Latest record has an artisan with both amounts and a before above zero |
| Follow-ups overdue | `outcomesOverdue` | A `DUE` follow-up more than 14 days past its due date |

The overdue tile counts follow-ups and its list shows workshops, so a workshop with two overdue
follow-ups is one row against two on the tile.

| Tile | Meaning |
|---|---|
| Adoption | Workshops whose latest record says a prototype was adopted, over workshops with a record |
| Units made | Units made since the workshops |
| Orders | Count and value |
| Exhibitions and fairs | Distinct events across all recorded follow-ups |
| Income change | Median of (now − before) / before across artisans with both amounts |
| Follow-ups overdue | `DUE` more than 14 days after the due date; the note gives those due now and those recorded |

## Stage 22

Stage 22 (`POST_WORKSHOP_FOLLOWUP`) also records 3, 6 and 12-month follow-ups, per final product. It
stays in the report unchanged. The outcomes page shows its rows read-only, matched to a checkpoint by
interval (`M3`, `M6`, `M12`); `AD_HOC` rows are listed apart. The two stay separate and are not
merged (owner's decision, 2026-12-22).

## How this document is kept true

`backend/tests/test_dw_outcome_reminders.py` holds the reminder rule and
`backend/tests/test_dw_outcomes_db.py` the permission and save on an approved workshop, and runs one
tile filter per branch of the register's filter against the register.
