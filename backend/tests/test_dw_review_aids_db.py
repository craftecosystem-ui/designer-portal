from __future__ import annotations

import asyncio
import os
import uuid
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services.stage_schema import stages
from prisma import Json

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL, reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL"
    ),
]

ACCOUNTS = {
    "ministry": "MINISTRY_ADMIN",
    "designer": "DESIGNER",
    "inspector": "INSPECTOR",
    "inspector2": "INSPECTOR",
    "ad": "ASSISTANT_DIRECTOR",
    "rd": "REGIONAL_DIRECTOR",
    "stranger_ad": "ASSISTANT_DIRECTOR",
    "admin": "ADMIN",
}

WORKSHOPS = {
    "batch": "PRE_SUBMISSION",
    "send_batch": "PRE_SUBMISSION",
    "clear": "PRE_SUBMISSION",
    "clear_then_note": "PRE_SUBMISSION",
    "revise_batch": "PRE_SUBMISSION",
    "officer": "PRE_SUBMISSION",
    "officer_closed": "IN_PROGRESS",
    "hand_in": "IN_PROGRESS",
    "report": "PRE_SUBMISSION",
    "groups_waiting": "NEEDS_REVISION",
    "resubmit": "NEEDS_REVISION",
    "race": "PRE_SUBMISSION",
    "refs": "PRE_SUBMISSION",
}


def _stage(index: int = 0) -> str:
    return stages()[index].key


async def _seed() -> dict[str, Any]:
    tag = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        people: dict[str, Any] = {}
        for slug, role in ACCOUNTS.items():
            people[slug] = await db.user.create(
                data={
                    "email": f"aids-{slug}-{tag}@example.org",
                    "name": f"{slug.title()} {tag}",
                    "role": role,
                    "passwordHash": hash_password("unused"),
                }
            )
        await db.designerroster.create(
            data={
                "email": f"aids-designer-{tag}@example.org",
                "fullName": "Roster row",
                "institution": "Directorate of Handicrafts",
                "isActive": True,
                "addedById": people["admin"].id,
            }
        )
        workshops: dict[str, Any] = {}
        for name, status_value in WORKSHOPS.items():
            row = await db.designworkshop.create(
                data={
                    "title": f"Aids {name} {tag}",
                    "createdById": people["designer"].id,
                    "status": status_value,
                    "submissionRound": 0 if status_value == "IN_PROGRESS" else 1,
                }
            )
            workshops[name] = row
            await db.designworkshopviewer.create(
                data={
                    "designWorkshopId": row.id,
                    "userId": people["designer"].id,
                    "grantedById": people["admin"].id,
                }
            )
            for inspector in ("inspector", "inspector2"):
                await db.designworkshopinspector.create(
                    data={
                        "designWorkshopId": row.id,
                        "userId": people[inspector].id,
                        "assignedById": people["admin"].id,
                    }
                )
        for name in ("officer", "officer_closed"):
            await db.designworkshopoversight.create(
                data={
                    "designWorkshopId": workshops[name].id,
                    "capacity": "ASSISTANT_DIRECTOR",
                    "userId": people["ad"].id,
                    "assignedById": people["admin"].id,
                }
            )
        await db.designworkshopoversight.create(
            data={
                "designWorkshopId": workshops["officer"].id,
                "capacity": "REGIONAL_DIRECTOR",
                "userId": people["rd"].id,
                "assignedById": people["admin"].id,
            }
        )
        return {"people": people, "workshops": {k: v.id for k, v in workshops.items()}, "tag": tag}
    finally:
        await db.disconnect()


_OPEN_CLIENTS: list[Any] = []


def _release_clients() -> None:
    while _OPEN_CLIENTS:
        _OPEN_CLIENTS.pop().__exit__(None, None, None)


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    seeded = asyncio.run(_seed())
    client = TestClient(app)
    client.__enter__()
    _OPEN_CLIENTS.append(client)
    seeded["client"] = client
    yield seeded
    _release_clients()


def _as(world: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(world['people'][slug].id)}"}


def _wid(world, name: str) -> str:
    return world["workshops"][name]


def _inspect(world, slug: str, name: str, verb: str, body: Any = None, method: str = "POST"):
    return world["client"].request(
        method,
        f"/api/design-workshop-inspections/{_wid(world, name)}/{verb}",
        json=body,
        headers=_as(world, slug),
    )


def test_an_inspector_files_a_tray_of_notes_in_one_request(world):
    answer = _inspect(
        world,
        "inspector",
        "batch",
        "feedback/batch",
        {
            "notes": [
                {"note": "Total is wrong.", "stageKey": _stage(0), "fieldKey": "venue"},
                {"note": "Add a photo.", "stageKey": _stage(1)},
                {"note": "Spell the cluster consistently."},
            ]
        },
    )
    assert answer.status_code == 201, answer.text
    body = answer.json()
    assert body["status"] == "PRE_SUBMISSION"
    assert len(body["inspectionFeedback"]) == 3
    assert all(row["editedSince"] is False for row in body["inspectionFeedback"])
    fields = {row["fieldKey"] for row in body["inspectionFeedback"]}
    assert "venue" in fields


def test_a_bad_note_refuses_the_whole_batch(world):
    answer = _inspect(
        world,
        "inspector2",
        "batch",
        "feedback/batch",
        {"notes": [{"note": "Fine."}, {"note": "Bad stage.", "stageKey": "NOT_A_STAGE"}]},
    )
    assert answer.status_code == 422
    read = world["client"].get(
        f"/api/design-workshop-inspections/{_wid(world, 'batch')}", headers=_as(world, "inspector2")
    )
    assert all(
        row["actorId"] != world["people"]["inspector2"].id
        for row in read.json()["inspectionFeedback"]
    )


def test_a_note_ends_the_verdict_and_a_verdict_is_refused_over_notes(world):
    assert _inspect(world, "inspector", "clear_then_note", "clearance").status_code == 200
    noted = _inspect(world, "inspector", "clear_then_note", "feedback", {"note": "One thing."})
    assert noted.status_code == 201
    assert noted.json()["myClearedAt"] is None
    refused = _inspect(world, "inspector", "clear_then_note", "clearance")
    assert refused.status_code == 422


def test_a_director_without_the_post_or_on_a_closed_report_is_refused(world):
    stranger = world["client"].post(
        f"/api/design-workshop-oversight/assigned/{_wid(world, 'officer')}/feedback",
        json={"note": "Hello."},
        headers=_as(world, "stranger_ad"),
    )
    assert stranger.status_code == 404
    closed = world["client"].post(
        f"/api/design-workshop-oversight/assigned/{_wid(world, 'officer_closed')}/feedback",
        json={"note": "Hello."},
        headers=_as(world, "ad"),
    )
    assert closed.status_code == 422


def test_a_stage_save_that_resubmits_keeps_a_copy_of_the_round(world):
    wid = _wid(world, "resubmit")
    saved = world["client"].put(
        f"/api/design-workshops/{wid}/stages/WORKSHOP_SETUP",
        json={"entries": [{"entityKey": "workshopSetup", "data": {"venue": "Barpali hall"}}]},
        headers=_as(world, "designer"),
    )
    assert saved.status_code == 200, saved.text
    read = world["client"].get(
        f"/api/design-workshop-approvals/{wid}", headers=_as(world, "ministry")
    )
    assert read.json()["status"] == "PRE_SUBMISSION"
    assert [s["round"] for s in read.json()["roundSnapshots"]] == [2]
    copy = world["client"].get(
        f"/api/design-workshop-approvals/{wid}/rounds/2", headers=_as(world, "ministry")
    )
    assert copy.status_code == 200 and copy.json()["round"] == 2


def test_handing_in_keeps_a_copy_of_the_round(world):
    wid = _wid(world, "hand_in")
    handed = world["client"].patch(
        f"/api/design-workshops/{wid}",
        json={"status": "PRE_SUBMISSION"},
        headers=_as(world, "designer"),
    )
    assert handed.status_code == 200, handed.text
    assert handed.json()["submissionRound"] == 1
    read = world["client"].get(
        f"/api/design-workshop-approvals/{wid}", headers=_as(world, "ministry")
    )
    assert [s["round"] for s in read.json()["roundSnapshots"]] == [1]
    copy = world["client"].get(
        f"/api/design-workshop-approvals/{wid}/rounds/1", headers=_as(world, "ministry")
    )
    assert copy.status_code == 200 and copy.json()["round"] == 1
    assert isinstance(copy.json()["stages"], dict)
    missing = world["client"].get(
        f"/api/design-workshop-approvals/{wid}/rounds/7", headers=_as(world, "ministry")
    )
    assert missing.status_code == 404
    seen = world["client"].get(
        f"/api/design-workshop-inspections/{wid}/rounds/1", headers=_as(world, "inspector")
    )
    assert seen.status_code == 200


def test_the_approver_reads_the_workshops_files(world):
    answer = world["client"].get(
        f"/api/design-workshop-approvals/{_wid(world, 'report')}/media",
        headers=_as(world, "ministry"),
    )
    assert answer.status_code == 200, answer.text
    refused = world["client"].get(
        f"/api/design-workshop-approvals/{_wid(world, 'report')}/media",
        headers=_as(world, "designer"),
    )
    assert refused.status_code == 403


def _with_db(work):
    _release_clients()

    async def run():
        await db.connect()
        try:
            return await work()
        finally:
            await db.disconnect()

    return asyncio.run(run())


def test_the_snapshot_purge_reaches_past_any_batch_of_deleted_workshops(world):
    from datetime import UTC, datetime, timedelta

    from app.services import design_workshop_review_aids as aids

    owner = world["people"]["designer"].id
    long_ago = datetime.now(UTC) - timedelta(days=400)
    recently = datetime.now(UTC) - timedelta(days=30)
    tag = uuid.uuid4().hex[:8]

    async def work():
        old_ids = [f"purge{tag}{n:04d}" for n in range(520)]
        await db.designworkshop.create_many(
            data=[
                {"id": wid, "title": f"Gone {wid}", "createdById": owner, "deletedAt": long_ago}
                for wid in old_ids
            ]
        )
        kept = await db.designworkshop.create(
            data={"title": f"Recent {tag}", "createdById": owner, "deletedAt": recently}
        )
        await db.dwroundsnapshot.create_many(
            data=[
                {"designWorkshopId": wid, "round": 1, "stages": Json({})}
                for wid in [*old_ids, kept.id]
            ]
        )
        await aids.purge_expired_snapshots(force=True)
        left_old = await db.dwroundsnapshot.count(where={"designWorkshopId": {"in": old_ids}})
        left_recent = await db.dwroundsnapshot.count(where={"designWorkshopId": kept.id})
        return left_old, left_recent

    assert _with_db(work) == (0, 1)


def test_stored_reports_are_purged_when_stale_or_their_workshop_is_gone(world, monkeypatch):
    from datetime import UTC, datetime, timedelta

    from app.services import design_workshop_review_aids as aids, s3

    deleted: list[str] = []
    monkeypatch.setattr(s3, "delete_object", deleted.append)
    owner = world["people"]["designer"].id
    tag = uuid.uuid4().hex[:8]

    async def work():
        live = await db.designworkshop.create(data={"title": f"Live {tag}", "createdById": owner})
        gone = await db.designworkshop.create(
            data={"title": f"Gone {tag}", "createdById": owner, "deletedAt": datetime.now(UTC)}
        )
        base = {"format": "PDF", "templateId": "DCH_STANDARD", "fileName": "r.pdf"}
        rows = {
            "fresh": await db.dwreportexport.create(
                data={**base, "designWorkshopId": live.id, "storageKey": f"reports/{tag}/fresh"}
            ),
            "stale": await db.dwreportexport.create(
                data={
                    **base,
                    "designWorkshopId": live.id,
                    "storageKey": f"reports/{tag}/stale",
                    "generatedAt": datetime.now(UTC) - timedelta(days=20),
                }
            ),
            "orphan": await db.dwreportexport.create(
                data={**base, "designWorkshopId": gone.id, "storageKey": f"reports/{tag}/orphan"}
            ),
            "delivery": await db.dwreportexport.create(
                data={
                    **base,
                    "designWorkshopId": live.id,
                    "storageKey": f"report-deliveries/{tag}/sent.pdf",
                    "generatedAt": datetime.now(UTC) - timedelta(days=20),
                }
            ),
        }
        await aids.purge_stored_reports()
        return {
            name: (await db.dwreportexport.find_unique(where={"id": row.id})).storageKey
            for name, row in rows.items()
        }

    keys = _with_db(work)
    assert keys == {
        "fresh": f"reports/{tag}/fresh",
        "stale": None,
        "orphan": None,
        "delivery": f"report-deliveries/{tag}/sent.pdf",
    }
    assert f"reports/{tag}/stale" in deleted and f"reports/{tag}/orphan" in deleted
    assert f"reports/{tag}/fresh" not in deleted


def test_a_note_filed_mid_clearance_wins(world, monkeypatch):
    from fastapi import HTTPException

    from app.services import design_workshop_review_aids as aids

    wid = _wid(world, "race")
    inspector = world["people"]["inspector"]

    async def work():
        record = await db.designworkshop.find_unique(where={"id": wid})
        actions = type(db.dwinspectionfeedback)
        real_count = actions.count
        calls = {"n": 0}

        async def count(self, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                await db.dwinspectionfeedback.create(
                    data={
                        "designWorkshopId": wid,
                        "round": record.submissionRound,
                        "actorId": inspector.id,
                        "note": "Filed meanwhile.",
                    }
                )
                return 0
            return await real_count(self, **kwargs)

        monkeypatch.setattr(actions, "count", count)
        try:
            await aids.clear_round(record, inspector)
        except HTTPException as refused:
            status_code = refused.status_code
        else:
            status_code = 200
        monkeypatch.undo()
        left = await db.dwinspectionclearance.count(
            where={"designWorkshopId": wid, "inspectorId": inspector.id}
        )
        return status_code, left

    assert _with_db(work) == (422, 0)


def _artisan_ref_slot() -> tuple[str, str, str]:
    for spec in stages():
        for entity in spec.entities:
            for field in entity.fields:
                if getattr(field, "ref_model", None) == "Artisan":
                    return spec.key, entity.key, field.key
    raise AssertionError("no stage field refers to an artisan")


def test_the_report_fingerprint_follows_the_viewer_and_the_records_it_cites(world):
    from app.services import design_workshop_review_aids as aids

    wid = _wid(world, "refs")
    people = world["people"]
    stage_key, entity_key, field_key = _artisan_ref_slot()

    async def work():
        artisan = await db.artisan.create(
            data={"name": "Sita Devi", "place": "Barpali", "createdById": people["designer"].id}
        )
        await db.dwstageentry.create(
            data={
                "designWorkshopId": wid,
                "stageKey": stage_key,
                "entityKey": entity_key,
                "data": Json({field_key: artisan.id}),
            }
        )
        record = await db.designworkshop.find_unique(where={"id": wid})

        async def digest(viewer):
            return await aids.report_fingerprint(record, fmt="PDF", options={}, viewer=viewer)

        as_ministry = await digest(people["ministry"])
        as_admin = await digest(people["admin"])
        as_designer = await digest(people["designer"])
        await db.artisan.update(where={"id": artisan.id}, data={"name": "Sita Devi Meher"})
        renamed = await digest(people["ministry"])
        return as_ministry, as_admin, as_designer, renamed

    as_ministry, as_admin, as_designer, renamed = _with_db(work)
    assert as_ministry == as_admin
    assert as_designer != as_ministry
    assert renamed != as_ministry
