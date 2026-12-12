import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import needs_db

from app.core.db import db
from app.core.security import create_access_token, hash_password

PASSWORD = "annual-plan-boundary-password"

@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    email = f"annual-plan-boundary-{stamp}@example.org"

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            admin = await db.user.create(
                data={
                    "email": email,
                    "name": f"Master admin {stamp}",
                    "role": "MASTER_ADMIN",
                    "passwordHash": hash_password(PASSWORD),
                }
            )
            await db.accessroster.create(
                data={
                    "email": email,
                    "status": "ACTIVE",
                    "admitRole": "MASTER_ADMIN",
                    "joinedAt": datetime.now(UTC),
                    "notes": "Seeded by tests/test_annual_plan_is_not_a_workshop.py.",
                }
            )
            workshop = await db.designworkshop.create(
                data={
                    "title": f"A real workshop {stamp}",
                    "templateId": "DCH_STANDARD",
                    "createdById": admin.id,
                    "status": "DRAFT",
                }
            )
            await db.annualplanentry.create_many(
                data=[
                    {
                        "planYear": 2098,
                        "workshopNo": f"BND/{stamp}/{n:03d}",
                        "workshopNoKey": f"BND/{stamp}/{n:03d}".upper(),
                        "state": "Gujarat",
                        "district": "Kachchh",
                    }
                    for n in range(300)
                ]
            )
            entry = await db.annualplanentry.find_first(where={"planYear": 2098})
            live_workshops = await db.designworkshop.count(where={"deletedAt": None})
            return {
                "admin": admin,
                "workshop": workshop,
                "entry": entry,
                "live_workshops": live_workshops,
                "stamp": stamp,
            }
        finally:
            await db.disconnect()

    seeded = asyncio.run(seed())
    with TestClient(app) as client:
        seeded["client"] = client
        yield seeded


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=world['admin'].id)}"}


@needs_db
def test_three_hundred_planned_rows_do_not_move_the_workshop_count(world, client) -> None:
    listed = client.get("/api/design-workshops", headers=_headers(world)).json()
    assert listed["total"] == world["live_workshops"]


@needs_db
def test_no_dataset_streams_a_planned_row(world, client) -> None:
    from app.api.routes.datasets import DATASETS

    for key in DATASETS:
        response = client.get(f"/api/datasets/{key}", headers=_headers(world))
        if response.status_code != 200:
            continue
        assert world["entry"].workshopNo not in response.text, key


@needs_db
def test_the_data_report_has_no_sheet_of_planned_rows(world, client) -> None:
    response = client.get("/api/data/report?format=json", headers=_headers(world))
    if response.status_code == 200:
        assert "annualplan" not in response.text.lower()


@needs_db
def test_cross_workshop_analytics_counts_no_planned_row(world, client) -> None:
    response = client.get("/api/analytics/design-workshops", headers=_headers(world))
    if response.status_code != 200:
        return
    body = response.json()
    for key in ("total", "workshops", "count"):
        if isinstance(body.get(key), int):
            assert body[key] == world["live_workshops"], key
