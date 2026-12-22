from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import db
from app.core.security import create_access_token, hash_password

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL, reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL"
    ),
]

ACCOUNTS = {
    "designer": "DESIGNER",
    "outsider": "DESIGNER",
    "officer": "ASSISTANT_DIRECTOR",
    "admin": "ADMIN",
    "ministry": "MINISTRY_ADMIN",
}

TILE_FILTERS = (
    "outcomesAdopted",
    "outcomesUnits",
    "outcomesOrders",
    "outcomesEvents",
    "outcomesIncome",
    "outcomesOverdue",
)


async def _seed() -> dict[str, Any]:
    tag = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        people = {
            slug: await db.user.create(
                data={
                    "email": f"outcomes-{slug}-{tag}@example.org",
                    "name": f"{slug.title()} {tag}",
                    "role": role,
                    "passwordHash": hash_password("unused"),
                }
            )
            for slug, role in ACCOUNTS.items()
        }
        workshop = await db.designworkshop.create(
            data={
                "title": f"Outcomes {tag}",
                "createdById": people["designer"].id,
                "status": "APPROVED",
                "approvedAt": datetime(2026, 1, 12, tzinfo=UTC),
                "submissionRound": 1,
                "endDate": datetime(2026, 1, 10, tzinfo=UTC),
            }
        )
        await db.designworkshopoversight.create(
            data={
                "designWorkshopId": workshop.id,
                "capacity": "ASSISTANT_DIRECTOR",
                "userId": people["officer"].id,
                "assignedById": people["admin"].id,
            }
        )
        return {"people": people, "workshop": workshop.id, "title": f"Outcomes {tag}"}
    finally:
        await db.disconnect()


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    seeded = asyncio.run(_seed())
    with TestClient(app) as client:
        seeded["client"] = client
        yield seeded


def _as(world: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(world['people'][slug].id)}"}


BODY = {
    "version": 0,
    "status": "RECORDED",
    "prototypeAdopted": True,
    "unitsMade": 40,
    "ordersCount": 3,
    "ordersValue": "12345.5",
    "events": [{"kind": "FAIR", "name": "Dilli Haat", "salesValue": "4500"}],
    "incomes": [{"artisanName": "Asha Devi", "monthlyIncomeBefore": "6000", "monthlyIncomeNow": "7500"}],
}


def test_the_designer_records_outcomes_on_an_approved_workshop_and_an_overseeing_officer_only_reads(world):
    client, wid = world["client"], world["workshop"]
    path = f"/api/design-workshops/{wid}/outcomes"

    page = client.get(path, headers=_as(world, "designer"))
    assert page.status_code == 200, page.text
    assert page.json()["canRecord"] is True
    assert [f["dueOn"] for f in page.json()["followUps"]] == ["2026-04-10", "2026-07-10", "2027-01-10"]

    saved = client.put(f"{path}/MONTH_3", json=BODY, headers=_as(world, "designer"))
    assert saved.status_code == 200, saved.text
    assert saved.json()["ordersValue"] == "12345.50"
    assert client.put(f"{path}/MONTH_3", json=BODY, headers=_as(world, "designer")).status_code == 409

    stored = next(f for f in client.get(path, headers=_as(world, "designer")).json()["followUps"] if f["checkpoint"] == "MONTH_3")
    assert stored["status"] == "RECORDED" and stored["version"] == 1
    assert stored["recordedByName"] == world["people"]["designer"].name
    assert [e["name"] for e in stored["events"]] == ["Dilli Haat"]
    assert stored["incomes"][0]["monthlyIncomeNow"] == "7500.00"

    read = client.get(path, headers=_as(world, "officer"))
    assert read.status_code == 200 and read.json()["canRecord"] is False
    refused = client.put(f"{path}/MONTH_6", json=BODY, headers=_as(world, "officer"))
    assert refused.status_code == 403
    assert client.get(path, headers=_as(world, "outsider")).status_code == 404

    for key in TILE_FILTERS:
        listed = client.get(
            "/api/ministry-dashboard/design-workshops",
            params={"search": world["title"], "attention": key},
            headers=_as(world, "ministry"),
        )
        assert listed.status_code == 200, (key, listed.text)
        assert [row["id"] for row in listed.json()["items"]] == [wid], key
