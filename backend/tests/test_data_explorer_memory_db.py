from __future__ import annotations

import asyncio
import contextlib
import uuid
from datetime import UTC, datetime
from typing import Any

from conftest import needs_db
from query_count_support import asgi_client

from app.core.db import db
from app.core.security import create_access_token

pytestmark = needs_db

STAMP = uuid.uuid4().hex[:8]


def _private(work: Any) -> Any:
    async def connected() -> Any:
        await db.connect()
        try:
            return await work()
        finally:
            await db.disconnect()

    return asyncio.run(connected())


def _auth(user: Any) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=user.id)}"}


async def _user(role: str, label: str) -> Any:
    return await db.user.create(
        data={
            "email": f"dx-{label}-{STAMP}-{uuid.uuid4().hex[:6]}@example.org",
            "name": f"Explorer {label}",
            "role": role,
            "canDownloadDataset": True,
        }
    )


async def _seed() -> dict[str, Any]:
    admin = await _user("MASTER_ADMIN", "admin")
    workshop = await db.workshop.create(
        data={"title": f"Memory {STAMP}", "date": datetime.now(UTC), "place": "Bagru", "createdById": admin.id}
    )
    artisan = await db.artisan.create(
        data={"name": f"Kamla {STAMP}", "place": "Bagru", "createdById": admin.id, "workshopId": workshop.id}
    )
    await db.workshopartisan.create(data={"workshopId": workshop.id, "artisanId": artisan.id})
    return {
        "admin": admin,
        "users": [admin.id],
        "workshop": workshop,
        "artisan": artisan,
        "media": [],
        "questions": [],
        "interviews": [],
    }


async def _cleanup(seed: dict[str, Any]) -> None:
    for step in (
        db.mediawaveform.delete_many(where={"mediaFileId": {"in": seed["media"]}}),
        db.questionnaireresponse.delete_many(where={"interviewId": {"in": seed["interviews"]}}),
        db.questionnaireinterview.delete_many(where={"id": {"in": seed["interviews"]}}),
        db.questionnairequestion.delete_many(where={"id": {"in": seed["questions"]}}),
        db.mediafile.delete_many(where={"id": {"in": seed["media"]}}),
        db.workshopartisan.delete_many(where={"artisanId": seed["artisan"].id}),
        db.artisan.delete_many(where={"id": seed["artisan"].id}),
        db.workshop.delete_many(where={"id": seed["workshop"].id}),
        db.datasavedview.delete_many(where={"ownerId": {"in": seed["users"]}}),
        db.datafoldervisit.delete_many(where={"userId": {"in": seed["users"]}}),
        db.datareportpreference.delete_many(where={"userId": {"in": seed["users"]}}),
        db.user.delete_many(where={"id": {"in": seed["users"]}}),
    ):
        with contextlib.suppress(Exception):
            await step


def _workshop_path(seed: dict[str, Any]) -> str:
    return f"by-workshop/{seed['workshop'].id}"


def test_report_choices_are_remembered_per_user_and_checked():
    async def work() -> dict[str, Any]:
        seed = await _seed()
        try:
            headers = _auth(seed["admin"])
            async with asgi_client() as client:
                empty = (await client.get("/api/data/report-options", headers=headers)).json()
                chosen = {
                    "sheets": ["Tools", "Artisans"],
                    "answers": "english",
                    "rows": "filtered",
                    "links": False,
                    "thumbnails": True,
                    "locale": "hi",
                    "extras": {"quotes": True},
                }
                saved = await client.put("/api/data/report-options", json={"options": chosen}, headers=headers)
                again = (await client.get("/api/data/report-options", headers=headers)).json()
                bad = await client.put(
                    "/api/data/report-options", json={"options": {"answers": "klingon"}}, headers=headers
                )
            return {"empty": empty, "saved": saved.json(), "again": again, "bad": bad.status_code, "chosen": chosen}
        finally:
            await _cleanup(seed)

    seen = _private(work)
    assert seen["empty"] == {"options": None}
    plain = {key: value for key, value in seen["chosen"].items() if key != "extras"}
    for answer in (seen["saved"], seen["again"]):
        kept = answer["options"]
        assert {key: value for key, value in kept.items() if key != "extras"} == plain
        assert kept["extras"]["quotes"] is True
        assert not any(on for key, on in kept["extras"].items() if key != "quotes")
    assert seen["saved"] == seen["again"]
    assert seen["bad"] == 422


def test_saved_views_are_private_until_shared_and_only_the_owner_changes_them():
    async def work() -> dict[str, Any]:
        seed = await _seed()
        try:
            other = await _user("MASTER_ADMIN", "other")
            seed["users"].append(other.id)
            mine, theirs = _auth(seed["admin"]), _auth(other)
            body = {
                "name": "Kamla tables",
                "path": _workshop_path(seed),
                "state": {"view": "tables", "sheet": "Tools", "q": "loom", "filters": {"type": "audio"}},
                "shared": False,
            }
            async with asgi_client() as client:
                made = (await client.post("/api/data/views", json=body, headers=mine)).json()
                hidden = await client.get(f"/api/data/views/{made['id']}", headers=theirs)
                hijack = await client.patch(
                    f"/api/data/views/{made['id']}", json={"name": "Mine now"}, headers=theirs
                )
                shared = (
                    await client.patch(f"/api/data/views/{made['id']}", json={"shared": True}, headers=mine)
                ).json()
                opened = (await client.get(f"/api/data/views/{made['id']}", headers=theirs)).json()
                listed = (await client.get("/api/data/views", headers=theirs)).json()
                refused = await client.delete(f"/api/data/views/{made['id']}", headers=theirs)
                bad = await client.post("/api/data/views", json={**body, "state": {"view": "map"}}, headers=mine)
                gone = await client.delete(f"/api/data/views/{made['id']}", headers=mine)
                after = await client.get(f"/api/data/views/{made['id']}", headers=mine)
            return {
                "made": made, "hidden": hidden.status_code, "hijack": hijack.status_code, "shared": shared,
                "opened": opened, "listed": listed, "refused": refused.status_code, "bad": bad.status_code,
                "gone": gone.status_code, "after": after.status_code,
            }
        finally:
            await _cleanup(seed)

    seen = _private(work)
    assert seen["made"]["mine"] is True and seen["made"]["shared"] is False
    assert seen["made"]["state"] == {"view": "tables", "sheet": "Tools", "q": "loom", "filters": {"type": "audio"}}
    assert seen["made"]["ownerName"] == "Explorer admin"
    assert seen["hidden"] == 404 and seen["hijack"] == 404 and seen["refused"] == 404
    assert seen["shared"]["shared"] is True
    assert seen["opened"]["mine"] is False and seen["opened"]["id"] == seen["made"]["id"]
    assert [v["id"] for v in seen["listed"]["shared"]] == [seen["made"]["id"]]
    assert seen["listed"]["mine"] == []
    assert seen["bad"] == 422
    assert seen["gone"] == 204 and seen["after"] == 404
