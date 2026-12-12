from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest
from conftest import needs_db
from ministry_exports_support import private, reset, settings_on

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import db
from app.services import ministry_exports as packs
from app.services.mailer import IST


def _ist(*parts: int) -> datetime:
    return datetime(*parts, tzinfo=IST)


def test_storage_keys_carry_the_revision_and_stay_out_of_media_and_backups() -> None:
    key = packs.storage_key(settings_on(), "2026-09", "SKILL_UPGRADATION", 3, "xlsx")
    assert (
        key
        == "exports/ministry/2026-09/SKILL_UPGRADATION/r3/DesignWorkshop_Ministry_2026-09_Skill-Upgradation_Monthly-Report.xlsx"
    )
    assert not key.startswith(("media/", "backups/"))


def _rows() -> list[Any]:
    async def work() -> list[Any]:
        return list(await db.ministryexportpack.find_many(order={"scheme": "asc"}))

    return private(work)


@needs_db
def test_a_second_run_in_the_same_month_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = settings_on()

    async def work() -> tuple[int, int]:
        await reset()
        first = await packs.ensure_scheduled("2026-09")
        second = await packs.ensure_scheduled("2026-09")
        return first, second

    first, second = private(work)
    before = {(row.scheme, row.revision, row.status) for row in _rows()}
    assert (first, second) == (7, 0)

    async def again() -> None:
        packs.reset_schedule_gate()
        monkeypatch.setattr(packs, "process_next_pack", _no_build)
        await packs.maybe_run(settings, _ist(2026, 10, 9, 12, 0))

    private(again)
    assert {(row.scheme, row.revision, row.status) for row in _rows()} == before


async def _no_build(*args: Any, **kwargs: Any) -> None:
    return None


@needs_db
def test_a_racing_insert_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    from prisma.errors import UniqueViolationError

    async def work() -> int:
        await reset()
        await db.ministryexportpack.create(
            data={
                "period": "2026-08",
                "scheme": "OTHER",
                "trigger": packs.ON_DEMAND,
                "status": packs.READY,
            }
        )
        actions = type(db.ministryexportpack)

        async def stale_find(self: Any, *args: Any, **kwargs: Any) -> list[Any]:
            return []

        with monkeypatch.context() as patch:
            patch.setattr(actions, "find_many", stale_find)
            return await packs.ensure_scheduled("2026-08")

    assert private(work) == 6
    rows = _rows()
    assert len(rows) == 7
    other = next(row for row in rows if row.scheme == "OTHER")
    assert other.trigger == packs.ON_DEMAND and other.revision == 1
    assert UniqueViolationError
