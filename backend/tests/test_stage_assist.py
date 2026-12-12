from __future__ import annotations

import os
import uuid

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services import stage_assist as sa, stage_computed as sc

SETUP = {"startDate": "2026-10-05", "endDate": "2026-10-09"}


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def test_an_absence_lowers_days_attended_and_the_completion_count():
    people = [{"name": "Asha", "absentDays": ["2"]}, {"name": "Ravi"}, {"name": ""}]
    assert sc.attended_days(people[0], [1, 2, 3]) == 2
    assert sc.roster_values(people, [1, 2, 3])["ROSTER_COMPLETED"] == 1
    assert sc.roster_values(people, [1, 2, 3])["ROSTER_COUNT"] == 2


def test_nothing_to_count_never_overwrites_a_typed_legacy_value():
    assert sc.roster_values([], [1, 2])["ROSTER_COUNT"] is None
    assert sc.attended_days({"name": "Asha"}, []) is None
    assert sc.survey_responses([], 0) is None


def _workshop(singletons=None, collections=None, **kw) -> sa.Workshop:
    return sa.Workshop(singletons or {}, collections or {}, **kw)


def test_an_unreadable_line_is_never_totalled_from_the_readable_half():
    proto = {"_entryId": "p1", "name": "Tote"}
    lines = [{"prototypeRef": "p1", "amount": "120.00"}, {"prototypeRef": "p1", "amount": "abc"}]
    assert (
        sa.prototype_cost_suggestions(_workshop({}, {"prototype": [proto], "materialUsage": lines}))
        == []
    )


def _costing() -> dict[str, list[dict]]:
    return {
        "prototype": [
            {"_entryId": "p1", "name": "Tote", "materialCost": "150", "labourCost": "400"}
        ],
        "materialUsage": [
            {
                "prototypeRef": "p1",
                "material": "Jute",
                "quantity": 2,
                "unit": "m",
                "rate": "60",
                "amount": "120.00",
            }
        ],
        "finalProduct": [{"_entryId": "f1", "name": "Tote bag", "prototypeRef": "p1"}],
        "costSheet": [{"_entryId": "c1", "productRef": "f1"}],
    }


def test_a_sheet_that_already_has_lines_or_costs_is_not_offered_them_again():
    data = _costing()
    data["costSheet"][0].update(materialCost="10", labourCost="20")
    data["costMaterialLine"] = [{"costSheetRef": "c1", "item": "Cotton"}]
    assert sa.costing_suggestions(_workshop({}, data)) == []


_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))
needs_db = pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")


@pytest.fixture(scope="module")
async def client():
    from fastapi.testclient import TestClient

    from app.core.db import db
    from app.core.security import create_access_token, hash_password
    from app.main import app

    await db.connect()
    try:
        user = await db.user.create(
            data={
                "email": f"assist-{uuid.uuid4().hex[:8]}@example.org",
                "name": "Assist Test",
                "role": "ADMIN",
                "passwordHash": hash_password("unused"),
            }
        )
    finally:
        await db.disconnect()
    with TestClient(app) as c:
        c.headers.update({"Authorization": f"Bearer {create_access_token(subject=user.id)}"})
        yield c


def _put(client, workshop_id: str, stage_key: str, entries: list[dict], replace: bool = True):
    response = client.put(
        f"/api/design-workshops/{workshop_id}/stages/{stage_key}",
        json={"entries": entries, "replaceCollections": replace},
    )
    assert response.status_code == 200, response.text
    return response.json()


@needs_db
@pytest.mark.anyio
async def test_a_roster_save_stores_its_counts_over_whatever_was_typed(client):
    workshop = client.post("/api/design-workshops", json={"title": "Assist roster"}).json()["id"]
    _put(client, workshop, sc.SETUP_STAGE, [{"entityKey": "workshopSetup", "data": SETUP}])
    _put(
        client,
        workshop,
        sc.ROSTER_STAGE,
        [
            {"entityKey": "workshopPlan", "data": {"totalArtisans": 40}},
            {
                "entityKey": "participant",
                "ordinal": 0,
                "data": {
                    "_clientKey": "p-a",
                    "name": "Asha",
                    "gender": "Female",
                    "absentDays": ["3"],
                },
            },
            {
                "entityKey": "participant",
                "ordinal": 1,
                "data": {
                    "_clientKey": "p-b",
                    "name": "Ravi",
                    "gender": "Male",
                    "attendedDays": 1,
                    "absentDays": [],
                },
            },
        ],
    )
    stored = client.get(f"/api/design-workshops/{workshop}/stages/{sc.ROSTER_STAGE}").json()
    assert stored["singleton"]["totalArtisans"] == 2
    assert stored["singleton"]["womenParticipants"] == 1
    days = {p["name"]: p["attendedDays"] for p in stored["collections"]["participant"]}
    assert days == {"Asha": 4, "Ravi": 5}

    _put(
        client,
        workshop,
        sc.ROSTER_STAGE,
        [
            {
                "entityKey": "participant",
                "ordinal": 2,
                "merge": True,
                "data": {"_clientKey": "p-c", "name": "Mina", "gender": "F"},
            }
        ],
        replace=False,
    )
    stored = client.get(f"/api/design-workshops/{workshop}/stages/{sc.ROSTER_STAGE}").json()
    assert stored["singleton"]["totalArtisans"] == 3
    assert stored["singleton"]["womenParticipants"] == 2

    assist = client.get(f"/api/design-workshops/{workshop}/stages/{sc.ROSTER_STAGE}/assist").json()
    assert assist["attendanceDays"] == [1, 2, 3, 4, 5]
    assert assist["suggestions"][0]["title"] == "Fill the schedule"

    closing = _put(
        client,
        workshop,
        sc.CLOSING_STAGE,
        [{"entityKey": "closing", "data": {"participantsCompleted": 99}}],
    )
    assert closing
    stored = client.get(f"/api/design-workshops/{workshop}/stages/{sc.CLOSING_STAGE}").json()
    assert stored["singleton"]["participantsCompleted"] == 2


@needs_db
@pytest.mark.anyio
async def test_a_legacy_typed_days_attended_survives_both_saves(client):
    workshop = client.post("/api/design-workshops", json={"title": "Assist typed"}).json()["id"]
    _put(client, workshop, sc.SETUP_STAGE, [{"entityKey": "workshopSetup", "data": SETUP}])
    schedule = [
        {"entityKey": sc.SCHEDULE_DAY, "ordinal": n, "data": {"dayNumber": n}} for n in range(1, 6)
    ]
    roster = [
        {
            "entityKey": "participant",
            "ordinal": 0,
            "data": {"_clientKey": "lg-a", "name": "Asha", "attendedDays": 3},
        }
    ]
    _put(client, workshop, sc.ROSTER_STAGE, schedule + roster)
    _put(client, workshop, sc.ROSTER_STAGE, schedule + roster)
    stored = client.get(f"/api/design-workshops/{workshop}/stages/{sc.ROSTER_STAGE}").json()
    assert [p["attendedDays"] for p in stored["collections"]["participant"]] == [3]
    _put(
        client,
        workshop,
        sc.CLOSING_STAGE,
        [
            {"entityKey": "closing", "data": {"participantsCompleted": 0}},
            {
                "entityKey": sc.CERTIFICATE,
                "ordinal": 0,
                "data": {"participantRef": "lg-a", "daysAttended": 3},
            },
        ],
    )
    stored = client.get(f"/api/design-workshops/{workshop}/stages/{sc.CLOSING_STAGE}").json()
    assert stored["singleton"]["participantsCompleted"] == 0
    assert [c["daysAttended"] for c in stored["collections"][sc.CERTIFICATE]] == [3]


@needs_db
@pytest.mark.anyio
async def test_the_assist_route_answers_every_stage_and_refuses_an_unknown_one(client):
    workshop = client.post("/api/design-workshops", json={"title": "Assist route"}).json()["id"]
    ok = client.get(f"/api/design-workshops/{workshop}/stages/REPORT_GENERATION/assist")
    assert ok.status_code == 200
    assert ok.json()["suggestions"][0]["values"] == {"templateId": "DCH_STANDARD"}
    assert client.get(f"/api/design-workshops/{workshop}/stages/NOPE/assist").status_code == 404
