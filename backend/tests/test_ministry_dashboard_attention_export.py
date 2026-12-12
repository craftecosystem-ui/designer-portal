from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import needs_db
from openpyxl import load_workbook

from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services import ministry_export as exports
from prisma import Json


def _entry(entity: str, data: dict[str, Any], ordinal: int = 0) -> Any:
    return SimpleNamespace(
        id=f"e-{entity}-{ordinal}", entityKey=entity, stageKey="X", ordinal=ordinal, data=data
    )


def test_the_workbook_masks_identity_numbers_and_withholds_custom_questions() -> None:
    record = SimpleNamespace(id="w1", title="Ajrakh", state="Gujarat", status="IN_PROGRESS")
    entries = [
        _entry(
            "participant",
            {"name": "Sita", "artisanCardNo": "PC12345678", "aadhaarNumber": "234567890124"},
        ),
        _entry("_custom", {"q1": "anything"}),
    ]
    payload, rows = exports.build_workbook(
        [(record, entries)],
        filters={"state": "Gujarat"},
        scope_label="Every workshop on the platform.",
        workshops_total=1,
        generated_at=datetime(2026, 10, 17, tzinfo=UTC),
    )
    assert rows == 1
    wb = load_workbook(BytesIO(payload))
    readme = [tuple(row) for row in wb.worksheets[0].iter_rows(values_only=True)]
    assert ("Identity numbers", "Masked to the last four characters.") in readme
    assert ("Designers' own questions", "1 rows not included.") in readme
    text = "\n".join(
        str(cell)
        for sheet in wb.worksheets[1:]
        for row in sheet.iter_rows(values_only=True)
        for cell in row
        if cell
    )
    assert "PC12345678" not in text and "234567890124" not in text
    assert "5678" in text and "0124" in text
    assert "Sita" in text


@pytest.fixture(scope="module")
def world() -> Any:
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    facts: dict[str, Any] = {"stamp": stamp}
    state = "Mizoram"

    async def seed() -> None:
        await db.connect()
        try:
            for slug, role in (
                ("ministry", "MINISTRY_ADMIN"),
                ("director", "ASSISTANT_DIRECTOR"),
                ("designer", "DESIGNER"),
            ):
                email = f"c14-{slug}-{stamp}@example.org"
                facts[slug] = await db.user.create(
                    data={
                        "email": email,
                        "name": f"C14 {slug} {stamp}",
                        "role": role,
                        "passwordHash": hash_password("c14-password-123"),
                    }
                )
                await db.accessroster.create(
                    data={
                        "email": email,
                        "status": "ACTIVE",
                        "admitRole": role,
                        "joinedAt": datetime.now(UTC),
                        "notes": "Seeded by tests/test_ministry_dashboard_attention_export.py.",
                    }
                )
            creator = facts["ministry"].id
            past = datetime.now(UTC) - timedelta(days=30)

            async def workshop(name: str, **data: Any) -> Any:
                return await db.designworkshop.create(
                    data={
                        "title": f"C14 {name} {stamp}",
                        "templateId": "DCH_STANDARD",
                        "createdById": creator,
                        **data,
                    }
                )

            facts["returned"] = await workshop("returned", status="NEEDS_REVISION", state=state)
            facts["overdue"] = await workshop(
                "overdue", status="IN_PROGRESS", endDate=past, state=state
            )
            facts["handed"] = await workshop("handed", status="SUBMITTED", endDate=past)
            await db.dwstageentry.create(
                data={
                    "designWorkshopId": facts["overdue"].id,
                    "stageKey": "WORKSHOP_PLAN_PARTICIPANTS_OPENING",
                    "entityKey": "participant",
                    "data": Json({"name": "Lalthan", "artisanCardNo": "MZ99887766"}),
                }
            )
            designer = facts["designer"]
            await db.sanctionorder.create(
                data={
                    "sanctionOrderNo": f"SO-C14-{stamp}",
                    "sanctionOrderKey": f"SOC14{stamp}".upper(),
                    "sanctionOrderDate": datetime(2026, 10, 1, tzinfo=UTC),
                    "sanctionAmount": "125000.50",
                    "designerUserId": designer.id,
                    "designerEmail": designer.email,
                    "designWorkshopId": facts["returned"].id,
                    "createdById": creator,
                }
            )
        finally:
            await db.disconnect()

    asyncio.run(seed())

    def headers(slug: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(subject=facts[slug].id)}"}

    listing = "/api/ministry-dashboard/design-workshops"
    with TestClient(app) as client:
        facts["summary"] = client.get(
            "/api/ministry-dashboard/summary", headers=headers("ministry")
        )
        facts["list_returned"] = client.get(
            listing, params={"search": stamp, "attention": "returned"}, headers=headers("ministry")
        )
        facts["list_overdue"] = client.get(
            listing, params={"search": stamp, "attention": "overdue"}, headers=headers("ministry")
        )
        facts["list_state"] = client.get(
            listing, params={"search": stamp, "state": state}, headers=headers("ministry")
        )
        facts["list_setup"] = client.get(
            listing,
            params={"search": stamp, "attention": "setupIncomplete"},
            headers=headers("ministry"),
        )
        exports_url = "/api/ministry-dashboard/stage-data-exports"
        facts["designer_request"] = client.post(exports_url, json={}, headers=headers("designer"))
        facts["requested"] = client.post(
            exports_url, json={"search": stamp, "attention": "overdue"}, headers=headers("ministry")
        )

    async def build() -> None:
        await db.connect()
        try:
            await exports.process_next_ministry_exports(worker_id="test", limit=50)
        finally:
            await db.disconnect()

    asyncio.run(build())

    with TestClient(app) as client:
        export_id = (
            facts["requested"].json().get("id") if facts["requested"].status_code == 202 else ""
        )
        facts["listed"] = client.get(exports_url, headers=headers("ministry"))
        facts["download"] = client.get(
            f"{exports_url}/{export_id}/download", headers=headers("ministry")
        )
        facts["someone_else"] = client.get(
            f"{exports_url}/{export_id}/download", headers=headers("director")
        )
    yield facts


@needs_db
def test_a_designer_cannot_ask_for_the_export(world: Any) -> None:
    assert world["designer_request"].status_code == 403


@needs_db
def test_the_export_is_built_in_the_background_and_masked(world: Any) -> None:
    assert world["requested"].status_code == 202, world["requested"].text
    assert world["requested"].json()["status"] == exports.QUEUED
    item = next(
        row
        for row in world["listed"].json()["items"]
        if row["id"] == world["requested"].json()["id"]
    )
    assert item["status"] == exports.READY, item
    assert item["workshopCount"] == 1
    assert item["createdAt"] and item["finishedAt"] and item["expiresAt"]
    assert item["filters"].get("attention") == "overdue"
    assert world["download"].status_code == 200, world["download"].text
    wb = load_workbook(BytesIO(world["download"].content))
    text = "\n".join(
        str(cell)
        for sheet in wb.worksheets
        for row in sheet.iter_rows(values_only=True)
        for cell in row
        if cell
    )
    assert "Lalthan" in text
    assert "MZ99887766" not in text and "7766" in text


@needs_db
def test_another_reader_cannot_download_somebody_elses_export(world: Any) -> None:
    assert world["someone_else"].status_code == 404
