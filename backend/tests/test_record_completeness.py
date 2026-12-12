from __future__ import annotations

import asyncio
import itertools
import json
import os
import pathlib
import random
import uuid
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.services import completeness as rc

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHARED = ROOT / "shared" / "record-completeness.json"
def _text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def table() -> dict[str, Any]:
    return json.loads(_text(SHARED))


def test_the_shared_vectors_hold():
    vectors = table()["vectors"]
    assert vectors, "a vector table that failed to load would pass vacuously"
    for vector in vectors:
        block = rc.evaluate(vector["kind"], vector["record"], vector["counts"])
        expect = vector["expect"]
        assert block["filled"] == expect["filled"], vector
        assert block["total"] == expect["total"], vector
        assert [m["key"] for m in block["missing"]] == expect["missing"], vector
        assert block["requiredMissing"] == expect["requiredMissing"], vector
        assert rc.sentence(block) == expect["sentence"], vector


_RELATIONS = {
    "artisan": ("media",),
    "product": ("media",),
    "tool": ("media",),
    "workshop": ("media", "artisans", "artisansLinked", "crafts", "craftsLinked"),
    "interview": ("media", "artisans", "responses"),
}
_MEDIA_POOL = (
    {"mediaType": "IMAGE", "status": "APPROVED"},
    {"mediaType": "IMAGE", "status": "REJECTED"},
    {"mediaType": "IMAGE", "status": "PENDING"},
    {"mediaType": "AUDIO", "status": "PENDING"},
    {"mediaType": "VIDEO", "status": "REJECTED"},
    {"mediaType": "PDF", "status": "APPROVED"},
)


def _live(media: list[dict[str, Any]], types: tuple[str, ...]) -> int:
    return sum(1 for m in media if m["mediaType"] in types and m["status"] != "REJECTED")


def _counts(kind: str, row: dict[str, Any]) -> dict[str, int]:
    media = row.get("media", [])
    if kind == "interview":
        return {
            "recordings": _live(media, ("AUDIO", "VIDEO")),
            "artisans": len(row["artisans"]),
            "answers": len(row["responses"]),
        }
    counts = {"photos": _live(media, ("IMAGE",))}
    if kind == "workshop":
        counts["artisans"] = len(set(row["artisans"]) | set(row["artisansLinked"]))
        counts["crafts"] = len(set(row["crafts"]) | set(row["craftsLinked"]))
    return counts


def _match_scalar(value: Any, cond: Any) -> bool:
    if isinstance(cond, dict):
        ok = True
        for op, arg in cond.items():
            if op == "in":
                ok &= value is not None and value in arg
            elif op == "not":
                ok &= value is not None and value != arg
            elif op == "equals":
                ok &= value == arg
            else:
                raise AssertionError(f"interpreter lacks scalar op {op}")
        return ok
    if cond is None:
        return value is None
    return value is not None and value == cond


def matches(row: dict[str, Any], where: dict[str, Any]) -> bool:
    for key, cond in where.items():
        if key == "AND":
            ok = all(matches(row, c) for c in (cond if isinstance(cond, list) else [cond]))
        elif key == "OR":
            ok = any(matches(row, c) for c in cond)
        elif key == "NOT":
            ok = not any(matches(row, c) for c in (cond if isinstance(cond, list) else [cond]))
        elif isinstance(cond, dict) and set(cond) & {"none", "some", "every"}:
            members = row[key]
            (op, sub), = cond.items()
            hits = [m for m in members if (matches(m, sub) if isinstance(m, dict) else True) or not sub]
            if sub and members and not isinstance(members[0], dict):
                raise AssertionError("a filter on a link list the interpreter stores as ids")
            ok = {"none": not hits, "some": bool(hits), "every": len(hits) == len(members)}[op]
        elif key == "id" and isinstance(cond, dict):
            ok = _match_scalar(row.get("id"), cond)
        else:
            ok = _match_scalar(row.get(key), cond)
        if not ok:
            return False
    return True


def _value_pool(kind: str, path: str, item: dict[str, Any]) -> list[Any]:
    if item["check"] == "notIn":
        return [*list(item["empty"]), "HIGH", "ARTISAN", "TRADITIONAL"]
    if path in rc.STRING_COLUMNS[kind]:
        return [None, "", "x", "y"]
    return [None, 0, 12.5, "2026-01-01T00:00:00Z"]


def _rows(kind: str, n: int, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    paths: dict[str, list[Any]] = {}
    for item in rc.rules_for(kind):
        for path in item.get("paths") or ([item["path"]] if "path" in item else []):
            paths.setdefault(path, _value_pool(kind, path, item))
    rows = []
    for index in range(n):
        row: dict[str, Any] = {"id": f"{kind}-{index}"}
        for path, pool in paths.items():
            row[path] = rng.choice(pool)
        for relation in _RELATIONS[kind]:
            if relation == "media":
                row[relation] = [dict(m) for m in rng.sample(_MEDIA_POOL, rng.choice([0, 0, 1, 2]))]
            else:
                row[relation] = rng.sample(["p", "q", "r"], rng.choice([0, 0, 1, 2]))
        rows.append(row)
    full = {"id": f"{kind}-full"}
    empty = {"id": f"{kind}-empty"}
    for item in rc.rules_for(kind):
        for path in item.get("paths") or ([item["path"]] if "path" in item else []):
            full[path] = "HIGH" if item["check"] == "notIn" else "x"
            empty[path] = item["empty"][0] if item["check"] == "notIn" else None
    for relation in _RELATIONS[kind]:
        full[relation] = [{"mediaType": "IMAGE", "status": "APPROVED"}, {"mediaType": "AUDIO", "status": "APPROVED"}] if relation == "media" else ["p"]
        empty[relation] = []
    return [*rows, full, empty]


def _expected(kind: str, mode: str, block: dict[str, Any]) -> bool:
    if mode == "incomplete":
        return bool(block["missing"])
    if mode == "required":
        return block["requiredMissing"] > 0
    return not block["missing"]


@pytest.mark.parametrize(("kind", "mode"), list(itertools.product(rc.KINDS, sorted(rc.MODES))))
def test_the_filter_selects_exactly_the_rows_the_meter_flags(kind, mode):
    where = rc.missing_where(kind, mode)
    rows = _rows(kind, 400, seed=hash((kind, mode)) & 0xFFFF)
    seen = {True: 0, False: 0}
    for row in rows:
        block = rc.evaluate(kind, row, _counts(kind, row))
        want = _expected(kind, mode, block)
        assert matches(row, where) == want, (kind, mode, row, block)
        seen[want] += 1
    if not (mode == "required" and not any(i["level"] == "required" for i in rc.rules_for(kind))):
        assert seen[True] and seen[False], (kind, mode, seen)


def test_a_bad_mode_is_refused():
    with pytest.raises(ValueError):
        rc.missing_where("artisan", "half")
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as caught:
        rc.filter_or_422("artisan", "half")
    assert caught.value.status_code == 422
    assert rc.filter_or_422("artisan", None) is None


def test_attach_carries_names_never_values():
    record = {
        "id": "a1", "aadhaarNumber": "XXXX XXXX 1234", "phone": "9876543210", "dos": "Greet first",
        "craftId": "craft-secret-id", "dateOfBirth": None,
    }

    class _Client:
        def __getattr__(self, _name: str) -> Any:
            return SimpleNamespace(group_by=lambda **_: _none())

    async def _none() -> list[Any]:
        return []

    out = asyncio.run(rc.attach("artisan", dict(record), _Client()))
    block = json.dumps(out["completeness"])
    for value in ("1234", "9876543210", "Greet first", "craft-secret-id"):
        assert value not in block


def test_a_failing_count_read_drops_the_block_and_never_the_response():
    class _Broken:
        def __getattr__(self, _name: str) -> Any:
            raise RuntimeError("no database")

    out = asyncio.run(rc.attach("tool", {"id": "t1"}, _Broken()))
    assert out == {"id": "t1"}


def _sibling() -> pathlib.Path | None:
    other = (
        "documentation-portal"
        if any(ROOT.glob("android/app/src/main/java/com/designprototype"))
        else "designer-portal"
    )
    for candidate in (os.environ.get("SIBLING_REPO"), ROOT.parent / other, pathlib.Path("C:/dev/IIT") / other):
        if candidate and (pathlib.Path(candidate) / "shared" / "record-completeness.json").is_file():
            return pathlib.Path(candidate)
    return None


def test_the_sibling_portal_carries_the_same_rules():
    sibling = _sibling()
    if sibling is None:
        pytest.skip("no sibling checkout carrying the rules (CI has one repository)")
    assert _text(sibling / "shared" / "record-completeness.json") == _text(SHARED)


def test_the_rules_endpoint_needs_a_sign_in():
    from app.api.router import api_router

    application = FastAPI()
    application.include_router(api_router)

    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(transport=transport, base_url="http://rc.test") as client:
            return await client.get("/api/records/completeness-rules")

    assert asyncio.run(run()).status_code == 401


from conftest import needs_db  # noqa: E402


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.core.db import db
    from app.core.security import create_access_token, hash_password
    from app.main import app

    tag = uuid.uuid4().hex[:8]

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            async def user(role: str) -> Any:
                return await db.user.create(
                    data={
                        "email": f"rc-{role.lower()}-{tag}@example.org",
                        "name": f"RC {role.title()}",
                        "role": role,
                        "passwordHash": hash_password("unused"),
                    }
                )

            owner, other, admin = await user("RESEARCHER"), await user("FIELD_CONTRIBUTOR"), await user("ADMIN")
            craft = await db.craft.create(data={"name": f"RC Craft {tag}"})
            location = await db.location.create(data={"latitude": 21.19, "longitude": 83.58})

            async def media(kind: str, fk: str, record_id: str, status: str = "APPROVED") -> None:
                await db.mediafile.create(
                    data={
                        "originalFilename": "f", "mediaType": kind, "mimeType": "image/jpeg",
                        "sizeBytes": 1, "bucket": "b", "objectKey": f"rc/{uuid.uuid4().hex}",
                        "uploadedById": owner.id, "status": status, fk: record_id,
                    }
                )

            base = {"place": "Bagru", "createdById": owner.id}
            artisans = {
                "no_start": await db.artisan.create(data={
                    **base, "name": f"No Start {tag}", "dateOfBirth": "1970-01-01T00:00:00Z",
                    "craftId": craft.id, "dos": "d", "donts": "n", "locationId": location.id,
                    "phone": "9876543210",
                }),
                "complete": await db.artisan.create(data={
                    **base, "name": f"Complete {tag}", "dateOfBirth": "1970-01-01T00:00:00Z",
                    "craftStartDate": "1990-01-01T00:00:00Z", "craftId": craft.id, "dos": "d",
                    "donts": "n", "locationId": location.id,
                }),
                "rejected_photo": await db.artisan.create(data={
                    **base, "name": f"Rejected Photo {tag}", "dateOfBirth": "1970-01-01T00:00:00Z",
                    "craftStartDate": "1990-01-01T00:00:00Z", "craftId": craft.id, "dos": "d",
                    "donts": "n", "locationId": location.id,
                }),
                "blank": await db.artisan.create(data={**base, "name": f"Blank {tag}", "dos": "", "donts": None}),
            }
            await media("IMAGE", "artisanId", artisans["complete"].id)
            await media("IMAGE", "artisanId", artisans["rejected_photo"].id, status="REJECTED")
            await media("AUDIO", "artisanId", artisans["rejected_photo"].id)

            pbase = {"craftName": "C", "place": "P", "artisanName": "A", "createdById": owner.id}
            products = [
                await db.productdocumentation.create(data={**pbase, "productName": f"P0 {tag}"}),
                await db.productdocumentation.create(data={
                    **pbase, "productName": f"P1 {tag}", "artisanId": artisans["complete"].id,
                    "sellingPrice": "0", "costOfMaking": "10", "timeTakenToCompleteProduct": "2 days",
                    "breadthInches": "3", "marketDemand": "HIGH",
                }),
            ]
            await media("IMAGE", "productId", products[1].id, status="PENDING")
            tbase = {"craftName": "C", "place": "P", "artisanName": "A", "createdById": owner.id}
            tools = [
                await db.tooldocumentation.create(data={**tbase, "toolkitName": f"T0 {tag}", "localName": ""}),
                await db.tooldocumentation.create(data={
                    **tbase, "toolkitName": f"T1 {tag}", "artisanId": artisans["complete"].id,
                    "localName": "L", "material": "Iron", "lengthInches": "1", "maker": "ARTISAN",
                    "traditionType": "MODERN", "replacementCost": "100",
                }),
            ]
            await media("IMAGE", "toolId", tools[1].id)
            wbase = {"place": "P", "createdById": owner.id, "date": "2026-01-01T00:00:00Z"}
            workshops = [
                await db.workshop.create(data={**wbase, "title": f"W0 {tag}"}),
                await db.workshop.create(data={
                    **wbase, "title": f"W1 {tag}", "startDate": "2026-01-01T00:00:00Z",
                    "endDate": "2026-01-03T00:00:00Z",
                }),
                await db.workshop.create(data={
                    **wbase, "title": f"W2 {tag}", "startDate": "2026-01-01T00:00:00Z",
                    "endDate": "2026-01-03T00:00:00Z",
                }),
            ]
            await db.workshopartisan.create(data={"workshopId": workshops[1].id, "artisanId": artisans["blank"].id})
            await db.workshopcraft.create(data={"workshopId": workshops[1].id, "craftId": craft.id})
            await db.artisan.update(where={"id": artisans["no_start"].id}, data={"workshopId": workshops[2].id})
            craft2 = await db.craft.create(data={"name": f"RC Craft Two {tag}", "workshopId": workshops[2].id})
            await media("IMAGE", "workshopId", workshops[1].id)
            await media("IMAGE", "workshopId", workshops[2].id)

            top = await db.questionnairesection.find_first(order={"sortOrder": "desc"})
            section = await db.questionnairesection.create(
                data={"code": f"RC_{tag}", "title": f"RC {tag}", "sortOrder": (top.sortOrder if top else 0) + 1}
            )
            question = await db.questionnairequestion.create(
                data={
                    "sectionId": section.id, "sectionCode": section.code, "sectionTitle": section.title,
                    "prompt": "Q", "sortOrder": 1,
                }
            )
            ibase = {"createdById": owner.id}
            interviews = [
                await db.questionnaireinterview.create(data={**ibase, "title": f"I0 {tag}", "place": " "}),
                await db.questionnaireinterview.create(data={
                    **ibase, "title": f"I1 {tag}", "interviewDate": "2026-01-01T00:00:00Z", "place": "P",
                    "language": "Hindi",
                }),
            ]
            await db.questionnaireinterviewartisan.create(
                data={"interviewId": interviews[1].id, "artisanId": artisans["complete"].id}
            )
            await db.questionnaireresponse.create(data={
                "interviewId": interviews[1].id, "questionId": question.id, "answerText": "A",
                "answeredById": owner.id,
            })
            await media("VIDEO", "questionnaireInterviewId", interviews[1].id)
            return {
                "tag": tag, "owner": owner, "other": other, "admin": admin, "craft": craft,
                "craft2": craft2, "artisans": {k: v.id for k, v in artisans.items()},
                "ids": {
                    "artisan": [a.id for a in artisans.values()],
                    "product": [p.id for p in products],
                    "tool": [t.id for t in tools],
                    "workshop": [w.id for w in workshops],
                    "interview": [i.id for i in interviews],
                },
                "auth": {
                    "owner": {"Authorization": f"Bearer {create_access_token(owner.id)}"},
                    "other": {"Authorization": f"Bearer {create_access_token(other.id)}"},
                    "admin": {"Authorization": f"Bearer {create_access_token(admin.id)}"},
                },
            }
        finally:
            await db.disconnect()

    seeded = asyncio.run(seed())
    with TestClient(app) as client:
        seeded["client"] = client
        yield seeded


_PATHS = {
    "artisan": "/api/artisans",
    "product": "/api/products",
    "tool": "/api/tools",
    "workshop": "/api/workshops",
    "interview": "/api/questionnaire/interviews",
}


def _list(world: dict[str, Any], kind: str, mode: str | None) -> list[dict[str, Any]]:
    params = {"createdBy": world["owner"].id, "pageSize": 100}
    if mode:
        params["completeness"] = mode
    response = world["client"].get(_PATHS[kind], params=params, headers=world["auth"]["owner"])
    assert response.status_code == 200, response.text
    return response.json()["items"]


@needs_db
@pytest.mark.parametrize("kind", rc.KINDS)
def test_postgres_agrees_with_the_meter_for_every_mode(world, kind):
    everything = _list(world, kind, None)
    ours = {row["id"]: row for row in everything if row["id"] in world["ids"][kind]}
    assert set(ours) == set(world["ids"][kind]), "the seeded rows did not come back"
    for mode in sorted(rc.MODES):
        got = {row["id"] for row in _list(world, kind, mode) if row["id"] in ours}
        want = {i for i, row in ours.items() if _expected(kind, mode, row["completeness"])}
        assert got == want, (kind, mode, got, want)
    assert any(row["completeness"]["missing"] for row in ours.values()), kind


@needs_db
def test_a_masked_viewer_sees_the_same_block_and_no_values(world):
    path = f"/api/artisans/{world['artisans']['no_start']}"
    mine = world["client"].get(path, headers=world["auth"]["owner"]).json()
    theirs = world["client"].get(path, headers=world["auth"]["other"]).json()
    assert theirs["completeness"] == mine["completeness"]
    assert "9876543210" not in json.dumps(theirs["completeness"])
