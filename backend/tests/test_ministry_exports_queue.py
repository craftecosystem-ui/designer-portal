from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Any

import pytest
from conftest import needs_db
from ministry_exports_support import (
    FakeBucket,
    make_user,
    make_workshop,
    private,
    reset,
    settings_on,
)

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import db
from app.services import ministry_exports as packs

pytestmark = needs_db

NOW = datetime(2026, 10, 1, 1, 0, tzinfo=UTC)


async def _pack(scheme: str = "OTHER", period: str = "2026-09", **extra: Any) -> Any:
    data = {
        "period": period,
        "scheme": scheme,
        "trigger": packs.SCHEDULED,
        "status": packs.QUEUED,
        "runAfter": NOW,
        **extra,
    }
    return await db.ministryexportpack.create(data=data)


def test_of_two_claimers_exactly_one_gets_the_row() -> None:
    async def work() -> list[Any]:
        await reset()
        row = await _pack()
        return list(await asyncio.gather(packs.claim(row, "a", NOW), packs.claim(row, "b", NOW)))

    results = private(work)
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    assert winners[0].status == packs.BUILDING and winners[0].attempts == 1


def test_a_stale_build_on_its_last_attempt_fails() -> None:
    async def work() -> Any:
        await reset()
        row = await _pack(status=packs.BUILDING, attempts=3, lockedAt=NOW - timedelta(hours=1))
        await packs.recover_stale(NOW)
        return await db.ministryexportpack.find_unique(where={"id": row.id})

    row = private(work)
    assert row.status == packs.FAILED and row.error


def _xlsx_sheets(body: bytes) -> list[str]:
    from openpyxl import load_workbook

    return load_workbook(BytesIO(body)).sheetnames


def test_a_pack_is_built_and_regenerating_writes_new_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    bucket = FakeBucket().install(monkeypatch)

    async def work() -> tuple[Any, Any]:
        await reset()
        owner = await make_user("ADMIN", "owner")
        await make_workshop(owner.id, "EXPOSURE_EXHIBITION", status="APPROVED", state="Odisha")
        await make_workshop(owner.id, "EXPOSURE_EXHIBITION", status="IN_PROGRESS", state="Assam")
        await _pack(scheme="EXPOSURE_EXHIBITION")
        first = await packs.process_next_pack(settings_on(), now=NOW)
        [again] = await packs.request_packs("2026-09", ["EXPOSURE_EXHIBITION"], owner.id)
        assert again.revision == 2 and again.status == packs.QUEUED and again.xlsxKey is None
        second = await packs.process_next_pack(settings_on())
        return first, second

    first, second = private(work)
    assert first.status == packs.READY and first.revision == 1
    assert first.counts["workshops"] >= 2
    assert "/r1/" in first.xlsxKey and "/r2/" in second.xlsxKey
    assert second.status == packs.READY and second.trigger == packs.ON_DEMAND
    assert {first.xlsxKey, first.pdfKey, second.xlsxKey, second.pdfKey} <= set(bucket.objects)
    assert bucket.objects[first.pdfKey].startswith(b"%PDF")
    assert _xlsx_sheets(bucket.objects[second.xlsxKey])[0] == "Summary"
    assert first.xlsxBytes == len(bucket.objects[first.xlsxKey]) and len(first.xlsxSha256) == 64


def test_a_storage_failure_is_retried_and_never_leaves_a_ready_row_without_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bucket = FakeBucket().install(monkeypatch)
    bucket.fail_puts = 1

    async def work() -> tuple[Any, Any]:
        await reset()
        owner = await make_user("ADMIN", "owner")
        await make_workshop(owner.id, "DESIGN_INTERVENTION", status="SUBMITTED")
        await _pack(scheme="DESIGN_INTERVENTION")
        failed = await packs.process_next_pack(settings_on(), now=NOW)
        retried = await packs.process_next_pack(settings_on(), now=NOW + timedelta(minutes=6))
        return failed, retried

    failed, retried = private(work)
    assert failed.status == packs.QUEUED and failed.xlsxKey is None and failed.error
    assert retried.status == packs.READY
    assert retried.xlsxKey in bucket.objects and retried.pdfKey in bucket.objects
    assert retried.error is None
