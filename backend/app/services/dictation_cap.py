from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from app.core.db import db

logger = logging.getLogger(__name__)


_IST = timezone(timedelta(hours=5, minutes=30))

DAY_BOUNDARY_PHRASE = "midnight India time"

CAP_UNAVAILABLE_DETAIL = "Today's allowance couldn't be checked just now. Nothing was saved. Try again in a minute."

CAP_RETRY_SECONDS = 60


class CapUnavailable(Exception):
    def __init__(self, cause: str) -> None:
        super().__init__(cause)
        self.detail = CAP_UNAVAILABLE_DETAIL
        self.retry_after_seconds = CAP_RETRY_SECONDS


def ist_day(now: datetime | None = None) -> str:
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(_IST).date().isoformat()



@dataclass(frozen=True, slots=True)
class Allowance:
    day: str
    limit: int | None
    used: int

    @property
    def uncapped(self) -> bool:
        return self.limit is None

    @property
    def remaining(self) -> int | None:
        if self.limit is None:
            return None
        return max(0, self.limit - self.used)

    @property
    def spent(self) -> bool:
        return self.limit is not None and self.used >= self.limit


def cap_refusal(allowance: Allowance) -> str | None:
    if not allowance.spent:
        return None
    if allowance.limit == 0:
        return (
            "Dictation isn't available right now — the daily allowance is set to none. Type the "
            "words in instead. An administrator can raise the allowance in Settings."
        )
    return (
        f"You have used all {allowance.limit} of today's dictations that go to the transcription "
        f"service, so this one cannot be written down there. Type the words in instead — your "
        f"allowance starts again after {DAY_BOUNDARY_PHRASE}."
    )


def allowance_payload(allowance: Allowance) -> dict[str, Any]:
    return {
        "dictationsLimit": allowance.limit,
        "dictationsUsed": allowance.used,
        "dictationsRemaining": allowance.remaining,
        "dictationDay": allowance.day,
    }


def configured_cap(row: Any) -> int | None:
    if row is None:
        return None
    value = getattr(row, "dwDictationDailyCap", None)
    if value is None:
        return None
    try:
        cap = int(value)
    except (TypeError, ValueError):
        logger.warning(
            "dictation_cap: the configured daily cap %r is not a number; treating the server as "
            "uncapped",
            value,
        )
        return None
    if cap < 0:
        logger.warning(
            "dictation_cap: the configured daily cap is %d, which is not a ceiling anybody meant; "
            "treating the server as uncapped. Set it to 0 to switch server dictation off, or to a "
            "positive number to cap it.",
            cap,
        )
        return None
    return cap



async def load_allowance(user_id: str, *, now: datetime | None = None) -> Allowance:
    import asyncio

    day = ist_day(now)
    try:
        settings_row, used = await asyncio.gather(_settings_row(), _used_today(user_id, day))
    except Exception as exc:
        logger.warning("dictation_cap: could not read %s's allowance for %s (%s)", user_id, day, exc)
        raise CapUnavailable(type(exc).__name__) from exc
    return Allowance(day=day, limit=configured_cap(settings_row), used=used)


async def _settings_row() -> Any | None:
    from app.services.app_settings import read_app_settings

    return await read_app_settings()


async def _used_today(user_id: str, day: str) -> int:
    row = await db.dwdictationdailyusage.find_unique(
        where={"userId_istDay": {"userId": user_id, "istDay": day}}
    )
    return int(getattr(row, "count", 0) or 0)


class CapSpent(Exception):
    pass


async def reserve(user_id: str, day: str, limit: int | None) -> int:
    if limit is not None and limit <= 0:
        raise CapSpent()
    try:
        await db.dwdictationdailyusage.upsert(
            where={"userId_istDay": {"userId": user_id, "istDay": day}},
            data={
                "create": {"userId": user_id, "istDay": day, "count": 0},
                "update": {"count": {"increment": 0}},
            },
        )
        where: dict[str, Any] = {"userId": user_id, "istDay": day}
        if limit is not None:
            where["count"] = {"lt": limit}
        claimed = await db.dwdictationdailyusage.update_many(
            where=where, data={"count": {"increment": 1}}
        )
    except Exception as exc:
        logger.warning(
            "dictation_cap: could not reserve a dictation for %s on %s (%s); refusing it", user_id, day, exc
        )
        raise CapUnavailable(type(exc).__name__) from exc
    if claimed != 1:
        raise CapSpent()
    try:
        return await _used_today(user_id, day)
    except Exception as exc:
        await refund(user_id, day)
        logger.warning(
            "dictation_cap: reserved a dictation for %s on %s but could not read the count back (%s); "
            "refusing it",
            user_id,
            day,
            exc,
        )
        raise CapUnavailable(type(exc).__name__) from exc


async def refund(user_id: str, day: str) -> None:
    try:
        await db.dwdictationdailyusage.update_many(
            where={"userId": user_id, "istDay": day, "count": {"gt": 0}},
            data={"count": {"decrement": 1}},
        )
    except Exception as exc:  # noqa: BLE001 - docs/INVARIANTS.md 15: a lost refund over-counts
        logger.warning(
            "dictation_cap: could not hand back a dictation to %s on %s (%s)", user_id, day, exc
        )
