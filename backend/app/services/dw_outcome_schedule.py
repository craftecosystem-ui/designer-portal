from __future__ import annotations

import logging
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

from app.core.config import Settings, get_settings
from app.core.db import db
from app.services import email_outbox, mailer, notifications
from app.services.stage_assist import FOLLOW_UP_MONTHS, add_months

logger = logging.getLogger(__name__)

CHECKPOINT_FOR_INTERVAL = {"M3": "MONTH_3", "M6": "MONTH_6", "M12": "MONTH_12"}
CHECKPOINT_MONTHS = {CHECKPOINT_FOR_INTERVAL[key]: months for key, months in FOLLOW_UP_MONTHS.items()}
CHECKPOINT_LABELS = {"MONTH_3": "3 months", "MONTH_6": "6 months", "MONTH_12": "12 months"}
CHECKPOINT_ADJECTIVES = {"MONTH_3": "3-month", "MONTH_6": "6-month", "MONTH_12": "12-month"}

DUE = "DUE"
REMINDER_GAP = timedelta(days=14)
REMINDER_HORIZON = timedelta(days=28)
RUN_HOUR_IST = 9
RETRY_AFTER = timedelta(hours=1)
REMINDER_BATCH = 200
LOOKUP_CHUNK = 500

_next_run: datetime | None = None


def day_of(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC).date() if value.tzinfo else value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def stored_day(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def close_date(end_date: Any, closing_date: Any) -> date | None:
    return day_of(end_date) or day_of(closing_date)


def planned_due_dates(closes_on: date) -> dict[str, date]:
    return {checkpoint: add_months(closes_on, months) for checkpoint, months in CHECKPOINT_MONTHS.items()}


def reminder_owed(
    *, status: str, due_on: date, reminder_count: int, reminded_on: date | None, today: date
) -> int | None:
    if status != DUE or due_on > today:
        return None
    if reminder_count == 0:
        return 1 if today - due_on <= REMINDER_HORIZON else None
    if reminder_count == 1 and reminded_on is not None and today - reminded_on >= REMINDER_GAP:
        return 2
    return None


def _status(row: Any) -> str:
    value = getattr(row, "status", None)
    return str(getattr(value, "value", value) or "")


def _checkpoint(row: Any) -> str:
    value = getattr(row, "checkpoint", None)
    return str(getattr(value, "value", value) or "")


async def close_dates_of(workshops: list[Any]) -> dict[str, date]:
    closes = {w.id: day for w in workshops if (day := day_of(getattr(w, "endDate", None)))}
    open_ids = [w.id for w in workshops if w.id not in closes]
    for start in range(0, len(open_ids), LOOKUP_CHUNK):
        rows = await db.dwstageentry.find_many(
            where={
                "designWorkshopId": {"in": open_ids[start : start + LOOKUP_CHUNK]},
                "entityKey": "closing",
                "deletedAt": None,
            },
            order={"updatedAt": "asc"},
        )
        for row in rows:
            day = day_of((row.data or {}).get("closingDate"))
            if day is not None:
                closes[row.designWorkshopId] = day
    return closes


async def ensure_follow_ups(closes: dict[str, date]) -> None:
    ids = sorted(closes)
    for start in range(0, len(ids), LOOKUP_CHUNK):
        await _ensure_chunk({wid: closes[wid] for wid in ids[start : start + LOOKUP_CHUNK]})


async def _ensure_chunk(closes: dict[str, date]) -> None:
    existing = await db.dwoutcomefollowup.find_many(where={"designWorkshopId": {"in": list(closes)}})
    have = {(row.designWorkshopId, _checkpoint(row)): row for row in existing}
    creates: list[dict[str, Any]] = []
    moves: dict[date, list[str]] = defaultdict(list)
    for workshop_id, closes_on in closes.items():
        for checkpoint, due in planned_due_dates(closes_on).items():
            row = have.get((workshop_id, checkpoint))
            if row is None:
                creates.append(
                    {"designWorkshopId": workshop_id, "checkpoint": checkpoint, "dueOn": stored_day(due)}
                )
            elif _status(row) == DUE and row.reminderCount == 0 and day_of(row.dueOn) != due:
                moves[due].append(row.id)
    if creates:
        await db.dwoutcomefollowup.create_many(data=creates, skip_duplicates=True)
    for due, row_ids in moves.items():
        await db.dwoutcomefollowup.update_many(
            where={"id": {"in": row_ids}, "status": DUE, "reminderCount": 0},
            data={"dueOn": stored_day(due)},
        )


async def ensure_for_workshop(record: Any) -> date | None:
    closes = await close_dates_of([record])
    closes_on = closes.get(record.id)
    if closes_on is not None and getattr(record, "deletedAt", None) is None:
        await ensure_follow_ups({record.id: closes_on})
    return closes_on


async def ensure_for_live_workshops() -> int:
    workshops = await db.designworkshop.find_many(where={"deletedAt": None})
    closes = await close_dates_of(workshops)
    await ensure_follow_ups(closes)
    return len(closes)


def _ist_day(moment: datetime) -> date:
    return moment.astimezone(mailer.IST).date()


async def _candidates(today: date) -> list[Any]:
    return await db.dwoutcomefollowup.find_many(
        where={
            "status": DUE,
            "dueOn": {"lte": stored_day(today)},
            "designWorkshop": {"is": {"deletedAt": None}},
            "OR": [
                {"reminderCount": 0, "dueOn": {"gte": stored_day(today - REMINDER_HORIZON)}},
                {"reminderCount": 1},
            ],
        },
        include={"designWorkshop": True},
        order={"dueOn": "asc"},
        take=REMINDER_BATCH,
    )


async def send_due_reminders(today: date, now: datetime, settings: Settings) -> int:
    sent = 0
    for row in await _candidates(today):
        reminded_on = _ist_day(row.remindedAt) if row.remindedAt else None
        owed = reminder_owed(
            status=_status(row),
            due_on=day_of(row.dueOn) or today,
            reminder_count=row.reminderCount,
            reminded_on=reminded_on,
            today=today,
        )
        if owed is None:
            continue
        people = await email_outbox.workshop_designers(row.designWorkshop)
        claimed = await db.dwoutcomefollowup.update_many(
            where={"id": row.id, "status": DUE, "reminderCount": row.reminderCount},
            data={"reminderCount": {"increment": 1}, "remindedAt": now},
        )
        if not claimed:
            continue
        await _remind(row, people, settings)
        sent += 1
    return sent


async def _remind(row: Any, people: list[Any], settings: Settings) -> None:
    record = row.designWorkshop
    checkpoint = _checkpoint(row)
    title = str(getattr(record, "title", "") or "your design workshop")
    link = f"/design-workshops/{record.id}/outcomes"
    due = day_of(row.dueOn)
    params = {
        "workshopId": record.id,
        "workshopTitle": title,
        "checkpointLabel": CHECKPOINT_ADJECTIVES.get(checkpoint, ""),
        "dueOn": due.isoformat() if due else "",
    }
    for person in people:
        await notifications.notify(
            person,
            mailer.OUTCOME_DUE,
            f"Record the {params['checkpointLabel']} outcomes of “{title}”",
            link=link,
            email_kind=mailer.OUTCOME_DUE,
            email_params=params,
            preference="emailWorkshopUpdates",
            settings=settings,
        )


async def run_daily_pass(now: datetime, settings: Settings) -> int:
    await ensure_for_live_workshops()
    return await send_due_reminders(_ist_day(now), now, settings)


def _next_run_after(moment: datetime) -> datetime:
    local = moment.astimezone(mailer.IST)
    opens = local.replace(hour=RUN_HOUR_IST, minute=0, second=0, microsecond=0)
    return (opens if local < opens else opens + timedelta(days=1)).astimezone(UTC)


async def maybe_run(settings: Settings | None = None, now: datetime | None = None) -> None:
    global _next_run
    moment = now or datetime.now(UTC)
    if _next_run is not None and moment < _next_run:
        return
    if moment.astimezone(mailer.IST).hour < RUN_HOUR_IST:
        _next_run = _next_run_after(moment)
        return
    _next_run = moment + RETRY_AFTER
    sent = await run_daily_pass(moment, settings or get_settings())
    _next_run = _next_run_after(moment)
    if sent:
        logger.info("Outcome reminders sent for %d follow-ups", sent)
