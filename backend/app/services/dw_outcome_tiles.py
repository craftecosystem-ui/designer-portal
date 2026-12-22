from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from statistics import median
from typing import Any

from app.core.db import db
from app.services import ministry_dashboard as register
from app.services.concurrency import gather_reads
from app.services.dw_outcome_schedule import (
    CHECKPOINT_MONTHS,
    DUE,
    REMINDER_GAP,
    day_of,
    ist_day,
    stored_day,
)
from app.services.dw_outcomes import money_text

RECORDED = "RECORDED"


def _workshop_scope(user: Any) -> dict[str, Any]:
    live: dict[str, Any] = {"deletedAt": None}
    scope = register.scope_clause(user)
    if scope is not None:
        live["AND"] = [scope]
    return {"designWorkshop": {"is": live}}


def _enum_text(value: Any) -> str:
    return str(getattr(value, "value", value) or "")


def latest_recorded(rows: list[Any]) -> list[Any]:
    latest: dict[str, Any] = {}
    for row in rows:
        held = latest.get(row.designWorkshopId)
        months = CHECKPOINT_MONTHS.get(_enum_text(row.checkpoint), 0)
        if held is None or months > CHECKPOINT_MONTHS.get(_enum_text(held.checkpoint), 0):
            latest[row.designWorkshopId] = row
    return list(latest.values())


def _adopted(row: Any) -> bool:
    return bool(row.prototypeAdopted) or any(p.adopted for p in row.prototypes or [])


def _units(row: Any) -> int:
    if row.unitsMade is not None:
        return int(row.unitsMade)
    return sum(int(p.unitsMade or 0) for p in row.prototypes or [] if p.adopted)


def _event_key(workshop_id: str, event: Any) -> tuple[str, str, str, str]:
    starts = day_of(event.startsOn)
    return (
        workshop_id,
        _enum_text(event.kind),
        " ".join(str(event.name or "").split()).casefold(),
        starts.isoformat() if starts else "",
    )


def distinct_event_kinds(rows: list[Any]) -> list[str]:
    kinds: dict[tuple[str, str, str, str], str] = {}
    for row in rows:
        for event in row.events or []:
            kinds.setdefault(_event_key(row.designWorkshopId, event), _enum_text(event.kind))
    return list(kinds.values())


def income_changes(rows: list[Any]) -> list[float]:
    changes = []
    for row in rows:
        for income in row.incomes or []:
            before, now = income.monthlyIncomeBefore, income.monthlyIncomeNow
            if before is None or now is None or Decimal(before) <= 0:
                continue
            changes.append(float((Decimal(now) - Decimal(before)) / Decimal(before) * 100))
    return changes


def summarise(rows: list[Any]) -> dict[str, Any]:
    latest = latest_recorded(rows)
    adopted = sum(1 for row in latest if _adopted(row))
    events = distinct_event_kinds(rows)
    changes = income_changes(latest)
    return {
        "adoption": {
            "workshops": len(latest),
            "adopted": adopted,
            "rate": round(adopted / len(latest) * 100, 1) if latest else None,
        },
        "unitsMade": sum(_units(row) for row in latest),
        "orders": {
            "count": sum(int(row.ordersCount or 0) for row in latest),
            "value": money_text(sum((Decimal(row.ordersValue or 0) for row in latest), Decimal(0))),
        },
        "events": {
            "exhibitions": events.count("EXHIBITION"),
            "fairs": events.count("FAIR"),
        },
        "income": {
            "artisans": len(changes),
            "medianChangePercent": round(median(changes), 1) if changes else None,
        },
    }


def _overdue_before(now: datetime | None) -> datetime:
    return stored_day(ist_day(now or datetime.now(UTC)) - REMINDER_GAP)


_LATEST_TESTS: dict[str, Callable[[Any], bool]] = {
    "outcomesAdopted": _adopted,
    "outcomesUnits": lambda row: _units(row) > 0,
    "outcomesOrders": lambda row: int(row.ordersCount or 0) > 0 or Decimal(row.ordersValue or 0) > 0,
    "outcomesIncome": lambda row: bool(income_changes([row])),
}


async def _latest_matching(user: Any, test: Callable[[Any], bool]) -> dict[str, Any]:
    rows = await db.dwoutcomefollowup.find_many(
        where={**_workshop_scope(user), "status": RECORDED}, include={"prototypes": True, "incomes": True}
    )
    return {"id": {"in": sorted(row.designWorkshopId for row in latest_recorded(list(rows)) if test(row))}}


async def register_filter(user: Any, key: str | None, *, now: datetime | None = None) -> dict[str, Any] | None:
    clean = (key or "").strip()
    test = _LATEST_TESTS.get(clean)
    if test is not None:
        return await _latest_matching(user, test)
    if clean == "outcomesEvents":
        return {"outcomeFollowUps": {"some": {"status": RECORDED, "events": {"some": {}}}}}
    if clean == "outcomesOverdue":
        return {"outcomeFollowUps": {"some": {"status": DUE, "dueOn": {"lt": _overdue_before(now)}}}}
    return None


async def outcome_tiles(user: Any, *, now: datetime | None = None) -> dict[str, Any]:
    scoped = _workshop_scope(user)
    today = ist_day(now or datetime.now(UTC))
    overdue_before = _overdue_before(now)
    due, overdue, recorded, rows = await gather_reads(
        db.dwoutcomefollowup.count(
            where={**scoped, "status": DUE, "dueOn": {"lte": stored_day(today), "gte": overdue_before}}
        ),
        db.dwoutcomefollowup.count(where={**scoped, "status": DUE, "dueOn": {"lt": overdue_before}}),
        db.dwoutcomefollowup.count(where={**scoped, "status": RECORDED}),
        db.dwoutcomefollowup.find_many(
            where={**scoped, "status": RECORDED},
            include={"prototypes": True, "events": True, "incomes": True},
        ),
    )
    return {
        "scope": "estate" if register.sees_whole_estate(user) else "posted",
        "scopeLabel": register.scope_label(user),
        "followUps": {"due": int(due), "recorded": int(recorded), "overdue": int(overdue)},
        **summarise(list(rows)),
    }
