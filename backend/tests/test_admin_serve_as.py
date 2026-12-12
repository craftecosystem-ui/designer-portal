import asyncio
import uuid
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import needs_db
from fastapi import HTTPException

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core import deps
from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services import access_roster, design_workshop_posts as posts


def test_is_admin_is_still_exactly_the_two_platform_tiers():
    for role in deps.ROLE_RANK:
        assert deps.is_admin(SimpleNamespace(role=role)) is (role in {"ADMIN", "MASTER_ADMIN"}), role
    assert frozenset({"MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"}) == posts.SERVING_ADMIN_ROLES


def _account(role: str) -> SimpleNamespace:
    return SimpleNamespace(id=f"u-{role}", name=role.title(), email=f"{role.lower()}@x.test", role=role)


class _Users:
    def __init__(self) -> None:
        self.by_id = {f"u-{role}": _account(role) for role in deps.ROLE_RANK}

    async def find_many(self, where=None, **_kwargs):
        return [self.by_id[uid] for uid in where["id"]["in"] if uid in self.by_id]


@pytest.fixture
def staffed(monkeypatch: pytest.MonkeyPatch):
    state: dict[str, Any] = {"held": {}, "authored": {}}

    async def _held(workshop_id, user_ids):
        ids = set(user_ids)
        return {uid: frozenset(p) for uid, p in state["held"].items() if uid in ids}

    async def _authored(workshop_id, user_ids):
        ids = set(user_ids)
        return {uid: frozenset(e) for uid, e in state["authored"].items() if uid in ids}

    async def _bars_nobody(emails):
        return set()

    monkeypatch.setattr(posts, "supervisory_posts_among", _held)
    monkeypatch.setattr(posts, "authorship_among", _authored)
    monkeypatch.setattr(access_roster, "barred_among", _bars_nobody)
    return state


def _inspect(monkeypatch, ids, *, appointing=None):
    from app.services import design_workshop_inspectors as inspectors

    monkeypatch.setattr(inspectors, "db", SimpleNamespace(user=_Users()))
    try:
        asyncio.run(inspectors._assert_every_id_may_inspect("w1", set(ids), appointing=appointing))
    except HTTPException as refusal:
        return refusal
    return None


@pytest.mark.parametrize("role", ["ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "PROFESSOR", "DESIGNER"])
def test_a_role_that_may_not_inspect_is_still_a_422(staffed, monkeypatch, role):
    refusal = _inspect(monkeypatch, {f"u-{role}"})
    assert refusal is not None and refusal.status_code == 422
    assert f"is a {role}" in refusal.detail


def _grant(monkeypatch, ids, *, workshop_id="w1", appointing=None):
    from app.services import design_workshop_viewers as viewers

    async def _admits_every_designer(found):
        return {u.email for u in found}

    monkeypatch.setattr(viewers, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(viewers, "_designers_the_roster_still_admits", _admits_every_designer)
    try:
        asyncio.run(
            viewers._assert_every_id_may_be_granted(
                set(ids), workshop_id=workshop_id, appointing=appointing
            )
        )
    except HTTPException as refusal:
        return refusal
    return None


def test_nobody_grants_themselves_designer_access(staffed, monkeypatch):
    refusal = _grant(monkeypatch, {"u-MINISTRY_ADMIN"}, appointing="u-MINISTRY_ADMIN")
    assert refusal is not None and refusal.status_code == 409
    assert "nobody appoints themselves" in refusal.detail


class _Delegate:
    def __init__(self, row: Any = None) -> None:
        self.row = row
        self.written: list[Any] = []

    async def find_unique(self, where=None, **_kwargs):
        return self.row

    async def update(self, **kwargs):
        self.written.append(kwargs)

    async def create(self, **kwargs):
        self.written.append(kwargs)

    async def count(self, **_kwargs):
        return 0


def _serving(monkeypatch, on: dict[str, dict[str, set[str]]]) -> None:
    async def _held(workshop_id, user_ids):
        ids = set(user_ids)
        return {uid: frozenset(p) for uid, p in on.get(workshop_id, {}).items() if uid in ids}

    monkeypatch.setattr(posts, "supervisory_posts_among", _held)


def test_the_questionnaire_form_patch_refuses_a_holder_everything_and_writes_nothing(monkeypatch):
    from app.api.routes import questionnaire_forms as forms
    from app.schemas.questionnaire import QuestionnaireUpdate

    record = SimpleNamespace(id="q1", ownerId="u-opener", designWorkshopId="w1")
    table = _Delegate(record)
    attached_to: list[str] = []

    async def _found(_questionnaire_id, _user):
        return record

    async def _attachable(workshop_id, _user):
        attached_to.append(workshop_id)

    async def _form(_questionnaire_id, **_kwargs):
        return {"id": "q1"}

    monkeypatch.setattr(forms, "_require_questionnaire", _found)
    monkeypatch.setattr(forms, "_require_attachable_workshop", _attachable)
    monkeypatch.setattr(forms, "load_form", _form)
    monkeypatch.setattr(forms, "db", SimpleNamespace(questionnaire=table))

    async def _no_reconcile(*_args, **_kwargs):
        return 0

    monkeypatch.setattr(forms.cross_portal_codes, "reconcile_form_question_codes", _no_reconcile)
    _serving(monkeypatch, {"w1": {"u-ADMIN": {"REGIONAL_DIRECTOR"}}})

    for body in (
        {"designWorkshopId": None},
        {"designWorkshopId": "w2"},
        {"designWorkshopId": "w1"},
        {"title": "Renamed by its director"},
        {"isActive": False},
    ):
        with pytest.raises(HTTPException) as refused:
            asyncio.run(
                forms.update_questionnaire("q1", QuestionnaireUpdate(**body), _account("ADMIN"))
            )
        assert refused.value.status_code == 403, body
        assert refused.value.detail == posts.write_refusal({"REGIONAL_DIRECTOR"})
    assert table.written == [], "a refused edit wrote to the questionnaire"
    assert attached_to == [], "the destination was asked before the holder was refused"

    asyncio.run(
        forms.update_questionnaire(
            "q1", QuestionnaireUpdate(designWorkshopId="w1"), _account("MASTER_ADMIN")
        )
    )
    assert attached_to == ["w1"]
    asyncio.run(
        forms.update_questionnaire(
            "q1", QuestionnaireUpdate(designWorkshopId=None), _account("MASTER_ADMIN")
        )
    )
    assert table.written[-1] == {"where": {"id": "q1"}, "data": {"designWorkshopId": None}}


@pytest.mark.parametrize("kind", ["artisan", "product", "tool"])
def test_a_refused_create_mints_no_location_and_no_craft(monkeypatch, kind):
    from app.api.routes import artisans, products, tools

    module, handler = {
        "artisan": (artisans, artisans.create_artisan),
        "product": (products, products.create_product),
        "tool": (tools, tools.create_tool),
    }[kind]
    reached: list[str] = []

    def _writer(name: str):
        async def _write(data, *_args, **_kwargs):
            reached.append(name)
            return data

        return _write

    async def _refused(_data, _user, *, filed_under):
        raise HTTPException(status_code=403, detail=posts.write_refusal({"INSPECTOR"}))

    async def _any_workshop(_user, _workshop_id, **_kwargs):
        return SimpleNamespace()

    monkeypatch.setattr(module, "assert_payload_workshop", _refused)
    monkeypatch.setattr(module, "enforce_workshop_submission", _any_workshop)
    monkeypatch.setattr(module, "attach_location", _writer("attach_location"))
    if hasattr(module, "resolve_craft_id"):
        monkeypatch.setattr(module, "resolve_craft_id", _writer("resolve_craft_id"))
    body = {
        "designWorkshopId": "w1",
        "craftName": "A craft the register lacks",
        "location": {"latitude": 21.19, "longitude": 83.58},
    }
    payload = SimpleNamespace(
        model_dump=lambda **_kwargs: dict(body), clientKey=None, duplicateAcknowledged=None
    )

    with pytest.raises(HTTPException) as refused:
        asyncio.run(handler(payload, current_user=_account("ADMIN")))
    assert refused.value.status_code == 403
    assert reached == [], f"a refused create reached {reached}"


class _Table:
    def __init__(self, *rows: Any) -> None:
        self.rows = list(rows)

    async def find_unique(self, where=None, **_kwargs):
        return next((row for row in self.rows if row.id == where["id"]), None)

    async def find_many(self, where=None, **_kwargs):
        return [
            row
            for row in self.rows
            if all(getattr(row, key, None) == value for key, value in (where or {}).items())
        ]


class _MediaWorld:
    def __init__(self, *, staged: dict[str, set[str]] | None = None, **tables: Any) -> None:
        self.staged = staged or {}
        self.asked: list[tuple[str, list[str], list[str]]] = []
        for name in (
            "artisan",
            "productdocumentation",
            "tooldocumentation",
            "questionnaireinterview",
            "process",
            "processstep",
            "mediafile",
            "dwailayer",
        ):
            setattr(self, name, tables.get(name, _Table()))

    async def query_raw(self, _sql, media_id, entity_keys, field_keys):
        self.asked.append((media_id, entity_keys, field_keys))
        return [{"id": workshop_id} for workshop_id in sorted(self.staged.get(media_id, set()))]


def _file_row(media_id: str = "m1", **columns: Any) -> SimpleNamespace:
    blank = dict.fromkeys(
        (
            "designWorkshopId",
            "linkedRecordType",
            "linkedRecordId",
            "artisanId",
            "productId",
            "toolId",
            "questionnaireInterviewId",
        )
    )
    return SimpleNamespace(id=media_id, **{**blank, **columns})


def test_a_file_belongs_to_every_workshop_that_names_it_by_any_of_five_ways(monkeypatch):
    from app.services.stage_schema import FieldType, stages

    world = _MediaWorld(
        staged={"m1": {"w-stage"}},
        artisan=_Table(SimpleNamespace(id="a1", designWorkshopId="w-artisan")),
        dwailayer=_Table(
            SimpleNamespace(sourceMediaId="m1", designWorkshopId="w-ai", deletedAt=None),
            SimpleNamespace(sourceMediaId="m1", designWorkshopId="w-gone", deletedAt="2026-10-01"),
        ),
    )
    monkeypatch.setattr(posts, "db", world)
    media = _file_row(
        designWorkshopId="w-filed",
        linkedRecordType="designWorkshop",
        linkedRecordId="w-tag",
        artisanId="a1",
    )
    found = asyncio.run(posts.media_design_workshop_ids(media))
    assert found == {"w-filed", "w-tag", "w-stage", "w-ai", "w-artisan"}

    [(media_id, entity_keys, field_keys)] = world.asked
    assert media_id == "m1"
    wanted = {
        f.key
        for spec in stages()
        for entity in spec.entities
        for f in entity.fields
        if f.type.is_media or f.type is FieldType.RICH_TEXT
    }
    assert set(field_keys) == wanted, "the stage scan does not read every field that holds a file"
    assert entity_keys, "the stage scan was narrowed to no entity at all"


PASSWORD = "admin-serve-as-password"

INTRO_STAGE = "INTRODUCTORY_ADMIN_DOCUMENTATION"
INTRO_ENTITY = "introduction"

ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("master", "MASTER_ADMIN", "Appointing Master Admin"),
    ("opener", "ADMIN", "Opening Admin"),
    ("ministry", "MINISTRY_ADMIN", "Serving Ministry Admin"),
    ("admin", "ADMIN", "Serving Admin"),
    ("master2", "MASTER_ADMIN", "Serving Master Admin"),
    ("ministryOpener", "MINISTRY_ADMIN", "Opening Ministry Admin"),
    ("ad", "ASSISTANT_DIRECTOR", "Assistant Director Tier"),
    ("rd", "REGIONAL_DIRECTOR", "Regional Director Tier"),
    ("inspector", "INSPECTOR", "Inspector Tier"),
    ("designer", "DESIGNER", "Rostered Designer"),
)

RECORD_PATHS: dict[str, str] = {
    "artisan": "/api/artisans",
    "product": "/api/products",
    "process": "/api/processes",
    "tool": "/api/tools",
    "interview": "/api/questionnaire/interviews",
    "questionnaire": "/api/questionnaires",
}


async def _seed_filed(
    kind: str, *, author: str, workshop_id: str | None, label: str, parent: str
) -> str:
    filed = {"designWorkshopId": workshop_id} if workshop_id else {}
    if kind == "questionnaire":
        form = await db.questionnaire.create(
            data={"title": f"Form {label}", "ownerId": author, **filed}
        )
        return form.id
    table, columns = {
        "artisan": (db.artisan, {"name": f"Artisan {label}", "place": "Barpali"}),
        "product": (
            db.productdocumentation,
            {
                "craftName": "Sambalpuri Ikat",
                "place": "Barpali",
                "artisanName": f"Artisan {label}",
                "productName": f"Ikat sari {label}",
            },
        ),
        "process": (db.process, {"name": f"Tie and dye {label}", "productId": parent}),
        "tool": (
            db.tooldocumentation,
            {
                "craftName": "Sambalpuri Ikat",
                "place": "Barpali",
                "artisanName": f"Artisan {label}",
                "toolkitName": f"Pit loom {label}",
            },
        ),
        "interview": (db.questionnaireinterview, {"title": f"Sitting {label}"}),
    }[kind]
    row = await table.create(data={**columns, "createdById": author, **filed})
    return row.id


def _first_field_of(kind: Any) -> tuple[str, str, str]:
    from app.services.stage_schema import stages

    for spec in stages():
        for entity in spec.entities:
            for field in entity.fields:
                if field.type is kind:
                    return spec.key, entity.key, field.key
    raise AssertionError(f"the registry has no {kind} field")


async def _seed_media(people: dict[str, Any], tag: str) -> dict[str, str]:
    from app.services.stage_schema import FieldType
    from prisma import Json

    author = people["master"].id
    held = await db.designworkshop.create(
        data={"title": f"Files while serving {tag}", "createdById": people["opener"].id}
    )
    free = await db.designworkshop.create(
        data={"title": f"Files nobody serves on {tag}", "createdById": people["opener"].id}
    )
    pictured = await db.artisan.create(
        data={
            "name": f"Pictured artisan {tag}",
            "place": "Barpali",
            "createdById": author,
            "designWorkshopId": held.id,
        }
    )
    unfiled = await db.artisan.create(
        data={"name": f"Unfiled artisan {tag}", "place": "Barpali", "createdById": author}
    )

    async def upload(label: str, *, kind: str = "IMAGE", by: str = author, **links: Any) -> str:
        row = await db.mediafile.create(
            data={
                "originalFilename": f"{label}.{'jpg' if kind == 'IMAGE' else 'm4a'}",
                "mediaType": kind,
                "mimeType": "image/jpeg" if kind == "IMAGE" else "audio/mp4",
                "sizeBytes": 2048,
                "bucket": "test-bucket",
                "objectKey": f"media/{by}/serve-as-{tag}-{label}",
                "uploadedById": by,
                **links,
            }
        )
        return row.id

    def tagged(workshop: Any) -> dict[str, str]:
        return {"linkedRecordType": "designWorkshop", "linkedRecordId": workshop.id}

    transcript = {"transcriptText": "As the artisan said it.", "transcriptStatus": "COMPLETED"}
    files = {
        "tagged": await upload("tagged", **tagged(held)),
        "staged": await upload("staged"),
        "rich": await upload("rich"),
        "filed": await upload("filed", kind="AUDIO", designWorkshopId=held.id, **transcript),
        "onRecord": await upload(
            "on-record", linkedRecordType="artisan", linkedRecordId=pictured.id, artisanId=pictured.id
        ),
        "ministryOwn": await upload("ministry-own", by=people["ministry"].id, **tagged(held)),
        "freeTagged": await upload("free-tagged", **tagged(free)),
        "freeMoved": await upload("free-moved", **tagged(free)),
        "freeAudio": await upload("free-audio", kind="AUDIO", designWorkshopId=free.id, **transcript),
        "freeKept": await upload("free-kept", **tagged(free)),
        "freeDeleted": await upload("free-deleted", **tagged(free)),
    }
    stage, entity, field = _first_field_of(FieldType.IMAGE)
    await db.dwstageentry.create(
        data={
            "designWorkshopId": held.id,
            "stageKey": stage,
            "entityKey": entity,
            "ordinal": 0,
            "data": Json({field: files["staged"]}),
        }
    )
    stage, entity, field = _first_field_of(FieldType.RICH_TEXT)
    placed = {"blocks": [{"kind": "IMAGE", "media": files["rich"], "spans": ["The seam."]}]}
    await db.dwstageentry.create(
        data={
            "designWorkshopId": held.id,
            "stageKey": stage,
            "entityKey": entity,
            "ordinal": 0,
            "data": Json({field: placed}),
        }
    )
    return {"held": held.id, "free": free.id, "pictured": pictured.id, "unfiled": unfiled.id, **files}


REVIEWED: dict[str, tuple[str, dict[str, str]]] = {
    "artisan": ("artisan", {"notes": "Corrected from the review queue."}),
    "product": ("product", {"remarks": "Corrected from the review queue."}),
    "process": ("process", {"notes": "Corrected from the review queue."}),
    "tool": ("tool", {"remarks": "Corrected from the review queue."}),
    "questionnaire": ("interview", {"notes": "Corrected from the review queue."}),
    "media": ("media", {"caption": "Corrected from the review queue."}),
}


async def _seed_the_later_doors(people: dict[str, Any], tag: str, *, parent: str) -> dict[str, Any]:
    author = people["designer"].id
    doors: dict[str, Any] = {}
    for place in ("held", "free"):
        workshop = await db.designworkshop.create(
            data={"title": f"The later doors, {place} {tag}", "createdById": people["opener"].id}
        )
        doors[place] = workshop.id
    for review_type, (kind, _fields) in REVIEWED.items():
        at: dict[str, str] = {}
        for place in ("held", "free"):
            if kind == "media":
                row = await db.mediafile.create(
                    data={
                        "originalFilename": f"reviewed-{place}.jpg",
                        "mediaType": "IMAGE",
                        "mimeType": "image/jpeg",
                        "sizeBytes": 2048,
                        "bucket": "test-bucket",
                        "objectKey": f"media/{author}/serve-as-{tag}-reviewed-{place}",
                        "uploadedById": author,
                        "designWorkshopId": doors[place],
                    }
                )
                at[place] = row.id
            else:
                at[place] = await _seed_filed(
                    kind,
                    author=author,
                    workshop_id=doors[place],
                    label=f"reviewed {review_type} {place} {tag}",
                    parent=parent,
                )
        doors[review_type] = at
    jobs: dict[str, str] = {}
    for place in ("held", "free"):
        recording = await db.mediafile.create(
            data={
                "originalFilename": f"retried-{place}.m4a",
                "mediaType": "AUDIO",
                "mimeType": "audio/mp4",
                "sizeBytes": 2048,
                "bucket": "test-bucket",
                "objectKey": f"media/{author}/serve-as-{tag}-retried-{place}",
                "uploadedById": author,
                "designWorkshopId": doors[place],
            }
        )
        job = await db.mediaprocessingjob.create(
            data={
                "jobType": "TRANSCRIPTION",
                "status": "FAILED",
                "mediaFileId": recording.id,
                "requestedById": author,
                "attempts": 3,
                "maxAttempts": 3,
                "error": "The provider was unreachable.",
            }
        )
        jobs[place] = job.id
    doors["jobs"] = jobs
    return doors


async def _seed_the_unfiled(people: dict[str, Any], tag: str, *, media: dict[str, str]) -> dict:
    from datetime import UTC, datetime

    from app.services import workshop_inference
    from app.services.stage_schema import FieldType
    from prisma import Json

    author = people["master"].id
    held = await db.designworkshop.create(
        data={"title": f"Unfiled while serving {tag}", "createdById": people["opener"].id}
    )
    crafts = await db.workshop.create(
        data={
            "title": f"Crafts workshop for the unfiled {tag}",
            "date": datetime(2026, 3, 2, tzinfo=UTC),
            "place": "Barpali",
            "createdById": author,
        }
    )
    ids: dict[str, Any] = {"held": held.id, "heldTitle": held.title, "crafts": crafts.id}

    async def record(kind: str, name: str, *, filed: bool) -> str:
        return await _seed_filed(
            kind,
            author=author,
            workshop_id=held.id if filed else None,
            label=f"unfiled {name} {tag}",
            parent="",
        )

    ids["filedArtisan"] = await record("artisan", "filedArtisan", filed=True)
    ids["looseArtisan"] = await record("artisan", "looseArtisan", filed=False)
    for name, filed in (
        ("filedProduct", True),
        ("mapRecordHeld", True),
        ("parentHeld", True),
        ("looseProduct", False),
        ("looseProductHolder", False),
        ("looseDiscard", False),
        ("mapProduct", False),
    ):
        ids[name] = await record("product", name, filed=filed)

    async def upload(label: str, **links: Any) -> str:
        row = await db.mediafile.create(
            data={
                "originalFilename": f"{label}.jpg",
                "mediaType": "IMAGE",
                "mimeType": "image/jpeg",
                "sizeBytes": 2048,
                "bucket": "test-bucket",
                "objectKey": f"media/{author}/serve-as-{tag}-unfiled-{label}",
                "uploadedById": author,
                **links,
            }
        )
        return row.id

    files = {
        "tagged": await upload("tagged", linkedRecordType="designWorkshop", linkedRecordId=held.id),
        "taggedLower": await upload(
            "tagged-lower", linkedRecordType="designworkshop", linkedRecordId=held.id
        ),
        "filed": await upload("filed", designWorkshopId=held.id),
        "staged": await upload("staged"),
        "onRecord": await upload(
            "on-record",
            linkedRecordType="artisan",
            linkedRecordId=ids["filedArtisan"],
            artisanId=ids["filedArtisan"],
        ),
        "otherTag": await upload(
            "other-tag", linkedRecordType="artisan", linkedRecordId=ids["looseArtisan"]
        ),
        "loose": await upload("loose"),
        "looseHolder": await upload("loose-holder"),
        "mapHeld": await upload(
            "map-held",
            linkedRecordType="product",
            linkedRecordId=ids["parentHeld"],
            productId=ids["parentHeld"],
        ),
        "mapFree": await upload("map-free"),
    }
    ids.update(files)
    stage, entity, field = _first_field_of(FieldType.IMAGE)
    await db.dwstageentry.create(
        data={
            "designWorkshopId": held.id,
            "stageKey": stage,
            "entityKey": entity,
            "ordinal": 0,
            "data": Json({field: files["staged"]}),
        }
    )

    run = await workshop_inference.run_ladder()
    listed = {row.id for plan in run.plans.values() for row in plan.rows}
    ids["listed"] = {
        name: ids[name] in listed
        for name in (
            *files,
            "filedArtisan",
            "looseArtisan",
            "filedProduct",
            "looseProduct",
        )
    }

    seeded = {*files.values(), *(media[key] for key in media if key not in _SEED_MEDIA_PLACES)}
    rows = await db.mediafile.find_many(where={"id": {"in": sorted(seeded)}})
    held_set = {held.id, media["held"]}
    by_file = {row.id: await posts.media_design_workshop_ids(row) for row in rows}
    ids["parity"] = {
        "fileByFile": sorted(mid for mid, found in by_file.items() if found & held_set),
        "batched": sorted(await posts.media_held_among(rows, held_set)),
        "asked": len(rows),
    }
    return ids


_SEED_MEDIA_PLACES = frozenset({"held", "free", "pictured", "unfiled"})


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    tag = uuid.uuid4().hex[:8]

    def address(slug: str) -> str:
        return f"serve-as-{slug.lower()}-{tag}@example.org"

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            people: dict[str, Any] = {}
            for slug, role, name in ACCOUNTS:
                people[slug] = await db.user.create(
                    data={
                        "email": address(slug),
                        "name": f"{name} {tag}",
                        "role": role,
                        "passwordHash": hash_password(PASSWORD),
                    }
                )
            await db.designerroster.create(
                data={
                    "email": address("designer"),
                    "fullName": "Rostered Designer",
                    "institution": "Directorate of Handicrafts",
                    "isActive": True,
                    "addedById": people["master"].id,
                }
            )
            await db.designerprofile.create(
                data={
                    "user": {"connect": {"id": people["opener"].id}},
                    "displayName": f"Opening Admin {tag}",
                    "biography": "Twelve years of administration, none of it fieldwork.",
                }
            )
            asked = await db.designworkshop.create(
                data={"title": f"Asked to join {tag}", "createdById": people["opener"].id}
            )
            request = await db.designworkshopaccessrequest.create(
                data={
                    "designWorkshopId": asked.id,
                    "requestedById": people["designer"].id,
                    "source": "MANUAL",
                }
            )
            author = people["master"].id
            craft = await db.craft.create(data={"name": f"Serve-as ikat {tag}"})
            parent = await db.productdocumentation.create(
                data={
                    "craftName": "Sambalpuri Ikat",
                    "place": "Barpali",
                    "artisanName": f"Parent artisan {tag}",
                    "productName": f"Parent sari {tag}",
                    "createdById": author,
                }
            )
            filing: dict[str, dict[str, dict[str, str]]] = {}
            for kind in RECORD_PATHS:
                for purpose in ("refused", "kept", "edited"):
                    ids: dict[str, str] = {}
                    for place in ("held", "free"):
                        workshop = await db.designworkshop.create(
                            data={
                                "title": f"Files a {kind}, {purpose}, {place} {tag}",
                                "createdById": people["opener"].id,
                            }
                        )
                        ids[place] = workshop.id
                    placed = [("atHeld", ids["held"]), ("atFree", ids["free"]), ("loose", None)]
                    if kind == "interview" and purpose == "edited":
                        placed += [
                            ("mergeHeld", ids["held"]),
                            ("mergeFree", ids["free"]),
                            ("mergeFreeToo", ids["free"]),
                        ]
                    for name, workshop_id in placed:
                        ids[name] = await _seed_filed(
                            kind,
                            author=author,
                            workshop_id=workshop_id,
                            label=f"{purpose} {name} {tag}",
                            parent=parent.id,
                        )
                    filing.setdefault(kind, {})[purpose] = ids
            media = await _seed_media(people, tag)
            return {
                "people": people,
                "tag": tag,
                "askedWorkshop": asked.id,
                "accessRequest": request.id,
                "craft": craft.id,
                "parentProduct": parent.id,
                "filing": filing,
                "media": media,
                "doors": await _seed_the_later_doors(people, tag, parent=parent.id),
                "unfiled": await _seed_the_unfiled(people, tag, media=media),
            }
        finally:
            await db.disconnect()

    seeded = asyncio.run(seed())
    with TestClient(app) as client:
        seeded["client"] = client
        yield seeded


def _headers(world: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(world['people'][slug].id)}"}


def _id(world: dict[str, Any], slug: str | None) -> str | None:
    return world["people"][slug].id if slug else None


def _open(world: dict[str, Any], title: str) -> str:
    response = world["client"].post(
        "/api/design-workshops",
        json={
            "title": f"{title} {world['tag']}",
            "craftName": "Sambalpuri Ikat",
            "clusterName": "Barpali",
        },
        headers=_headers(world, "opener"),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _officers(world, workshop_id, *, as_slug="master", **slots):
    body: dict[str, Any] = {}
    if "ad" in slots:
        body["assistantDirectorId"] = _id(world, slots["ad"])
    if "rd" in slots:
        body["regionalDirectorId"] = _id(world, slots["rd"])
    return world["client"].put(
        f"/api/design-workshop-oversight/{workshop_id}",
        json=body,
        headers=_headers(world, as_slug),
    )


def _inspectors(world, workshop_id, slugs, *, as_slug="master"):
    return world["client"].put(
        f"/api/design-workshop-inspections/{workshop_id}/inspectors",
        json={"userIds": [_id(world, s) for s in slugs]},
        headers=_headers(world, as_slug),
    )


def _designers(world, workshop_id, slugs, *, as_slug="master"):
    return world["client"].put(
        f"/api/design-workshop-oversight/{workshop_id}/designers",
        json={"userIds": [_id(world, s) for s in slugs]},
        headers=_headers(world, as_slug),
    )


def _viewers(world, workshop_id, slugs, *, as_slug="master"):
    return world["client"].put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [_id(world, s) for s in slugs]},
        headers=_headers(world, as_slug),
    )


def _write(world, workshop_id, slug, text="Revive the Barpali ikat motifs for a new market."):
    return world["client"].put(
        f"/api/design-workshops/{workshop_id}/stages/{INTRO_STAGE}",
        json={
            "entries": [{"entityKey": INTRO_ENTITY, "data": {"purpose": text}, "merge": True}],
            "replaceCollections": False,
        },
        headers=_headers(world, slug),
    )


@needs_db
def test_nobody_appoints_themselves_to_any_of_the_four_posts(world):
    workshop_id = _open(world, "Self appointment")
    for response in (
        _officers(world, workshop_id, ad="master"),
        _inspectors(world, workshop_id, ["master"]),
        _designers(world, workshop_id, ["master"]),
        _viewers(world, workshop_id, ["master"]),
    ):
        assert response.status_code == 409, response.text
        assert "nobody appoints themselves" in response.json()["detail"]

    staffing = world["client"].get(
        f"/api/design-workshop-oversight/{workshop_id}", headers=_headers(world, "master")
    ).json()
    assert staffing["oversight"] == [] and staffing["designers"] == [], "a refusal wrote anyway"
    panel = world["client"].get(
        f"/api/design-workshop-inspections/{workshop_id}/inspectors",
        headers=_headers(world, "master"),
    ).json()
    assert panel["inspectors"] == []


@needs_db
def test_one_person_never_holds_both_director_posts_on_one_workshop(world):
    workshop_id = _open(world, "Both directors")
    both = _officers(world, workshop_id, ad="ministry", rd="ministry")
    assert both.status_code == 409, both.text
    assert "both the Assistant Director and the Regional Director" in both.json()["detail"]

    assert _officers(world, workshop_id, ad="ministry").status_code == 200
    later = _officers(world, workshop_id, rd="ministry")
    assert later.status_code == 409, "the second slot was taken in a second save"

    swapped = _officers(world, workshop_id, ad="admin", rd="ministry")
    assert swapped.status_code == 200, swapped.text
    assert {row["capacity"]: row["userId"] for row in swapped.json()["oversight"]} == {
        "ASSISTANT_DIRECTOR": _id(world, "admin"),
        "REGIONAL_DIRECTOR": _id(world, "ministry"),
    }


@needs_db
def test_an_inspector_never_supervises_the_workshop_and_a_supervisor_never_inspects_it(world):
    workshop_id = _open(world, "Inspector and supervisor")
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200

    as_director = _officers(world, workshop_id, rd="admin")
    assert as_director.status_code == 409, as_director.text
    assert "inspects this workshop" in as_director.json()["detail"]

    assert _officers(world, workshop_id, ad="ministry").status_code == 200
    as_inspector = _inspectors(world, workshop_id, ["admin", "ministry"])
    assert as_inspector.status_code == 409, as_inspector.text
    assert "is this workshop's Assistant Director, so they cannot also inspect it" in (
        as_inspector.json()["detail"]
    )
    panel = world["client"].get(
        f"/api/design-workshop-inspections/{workshop_id}/inspectors",
        headers=_headers(world, "master"),
    ).json()
    assert [row["userId"] for row in panel["inspectors"]] == [_id(world, "admin")]


@needs_db
def test_an_author_never_inspects_or_supervises_the_workshop(world):
    workshop_id = _open(world, "Authored")
    assert _designers(world, workshop_id, ["ministry"]).status_code == 200
    for response in (
        _inspectors(world, workshop_id, ["ministry"]),
        _officers(world, workshop_id, ad="ministry"),
    ):
        assert response.status_code == 409, response.text
        assert "holds designer access to this workshop" in response.json()["detail"]

    assert _write(world, workshop_id, "master2").status_code == 200
    stage_writer = _inspectors(world, workshop_id, ["master2"])
    assert stage_writer.status_code == 409, stage_writer.text
    assert "has written this workshop's stages" in stage_writer.json()["detail"]


@needs_db
def test_a_post_holder_is_refused_designer_access_to_the_workshop(world):
    workshop_id = _open(world, "Post holder as designer")
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200
    assert _officers(world, workshop_id, ad="ministry").status_code == 200

    for response in (
        _viewers(world, workshop_id, ["admin"]),
        _designers(world, workshop_id, ["admin"]),
        _viewers(world, workshop_id, ["ministry"]),
        _designers(world, workshop_id, ["ministry"]),
    ):
        assert response.status_code == 409, response.text
        assert "cannot also be given designer access" in response.json()["detail"]


@needs_db
def test_a_post_holder_cannot_write_the_workshop_even_through_the_admin_route(world):
    workshop_id = _open(world, "Read only while serving")
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200
    assert _officers(world, workshop_id, ad="master2").status_code == 200

    stage = _write(world, workshop_id, "admin")
    assert stage.status_code == 403, stage.text
    assert "You are this workshop's inspector" in stage.json()["detail"]
    header = world["client"].patch(
        f"/api/design-workshops/{workshop_id}",
        json={"title": "Renamed by its inspector"},
        headers=_headers(world, "admin"),
    )
    assert header.status_code == 403, header.text
    delete = world["client"].delete(
        f"/api/design-workshops/{workshop_id}", headers=_headers(world, "admin")
    )
    assert delete.status_code == 403, delete.text

    supervisor = _write(world, workshop_id, "master2")
    assert supervisor.status_code == 403, supervisor.text
    assert "You are this workshop's Assistant Director" in supervisor.json()["detail"]

    read = world["client"].get(
        f"/api/design-workshops/{workshop_id}", headers=_headers(world, "admin")
    )
    assert read.status_code == 200, read.text

    assert _inspectors(world, workshop_id, []).status_code == 200
    assert _officers(world, workshop_id, ad=None).status_code == 200
    assert _write(world, workshop_id, "admin").status_code == 200
    assert _write(world, workshop_id, "master2").status_code == 200


@needs_db
def test_a_content_admin_holding_a_post_is_still_refused_the_workshop(world):
    workshop_id = _open(world, "Content admin serving")
    assert _officers(world, workshop_id, ad="ministry").status_code == 200

    stage = _write(world, workshop_id, "ministry")
    assert stage.status_code == 403, stage.text
    assert "You are this workshop's Assistant Director" in stage.json()["detail"]
    delete = world["client"].delete(
        f"/api/design-workshops/{workshop_id}", headers=_headers(world, "ministry")
    )
    assert delete.status_code == 403, delete.text

    assert _officers(world, workshop_id, ad=None).status_code == 200
    assert _write(world, workshop_id, "ministry").status_code == 200


@needs_db
def test_a_post_holder_cannot_import_an_artisan_list_into_the_workshop(world):
    workshop_id = _open(world, "Artisans while serving")
    assert _officers(world, workshop_id, rd="ministry").status_code == 200

    def upload(slug: str):
        return world["client"].post(
            f"/api/design-workshop-oversight/{workshop_id}/artisans/upload",
            files={"file": ("artisans.xlsx", b"never read", "application/octet-stream")},
            headers=_headers(world, slug),
        )

    refused = upload("ministry")
    assert refused.status_code == 403, refused.text
    assert "You are this workshop's Regional Director" in refused.json()["detail"]

    passed_the_gate = upload("master")
    assert passed_the_gate.status_code == 422, passed_the_gate.text
    assert "no venue location" in passed_the_gate.json()["detail"]


@needs_db
def test_a_post_holder_cannot_change_the_designer_team_or_unfile_an_artisan(world):
    workshop_id = _open(world, "Team while serving")
    client = world["client"]
    assert _officers(world, workshop_id, rd="ministry").status_code == 200
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200

    def name_the_designer(slug: str):
        return client.put(
            f"/api/design-workshop-oversight/{workshop_id}/designer",
            json={"designerId": _id(world, "designer")},
            headers=_headers(world, slug),
        )

    def unfile(slug: str):
        return client.delete(
            f"/api/design-workshop-oversight/{workshop_id}/artisans/no-such-artisan",
            headers=_headers(world, slug),
        )

    as_director = posts.write_refusal({"REGIONAL_DIRECTOR"})
    as_inspector = posts.write_refusal({"INSPECTOR"})
    for response, sentence in (
        (_designers(world, workshop_id, ["designer"], as_slug="ministry"), as_director),
        (name_the_designer("ministry"), as_director),
        (unfile("ministry"), as_director),
        (_viewers(world, workshop_id, ["designer"], as_slug="admin"), as_inspector),
    ):
        assert response.status_code == 403, response.text
        assert response.json()["detail"] == sentence

    staffing = client.get(
        f"/api/design-workshop-oversight/{workshop_id}", headers=_headers(world, "master")
    ).json()
    assert staffing["designers"] == [], "a refused team write landed anyway"

    assert _designers(world, workshop_id, ["designer"]).status_code == 200
    renamed = name_the_designer("master")
    assert renamed.status_code == 200, renamed.text
    unfiled = unfile("master")
    assert unfiled.status_code == 200, unfiled.text
    assert unfiled.json() == {"unlinked": False}
    assert _viewers(world, workshop_id, ["designer"]).status_code == 200


@needs_db
def test_a_post_holder_decides_no_access_request_and_prints_no_card_but_lists_them(world):
    workshop_id = world["askedWorkshop"]
    client = world["client"]
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200

    def decide(slug: str, decision: str):
        return client.post(
            f"/api/design-workshop-access/requests/{world['accessRequest']}/decide",
            json={"status": decision},
            headers=_headers(world, slug),
        )

    def print_a_card(slug: str):
        return client.post(
            "/api/design-workshop-access/grants",
            json={"recordId": workshop_id, "maxUses": 3},
            headers=_headers(world, slug),
        )

    for response in (decide("admin", "GRANTED"), decide("admin", "DENIED"), print_a_card("admin")):
        assert response.status_code == 403, response.text
        assert response.json()["detail"] == posts.write_refusal({"INSPECTOR"})

    cards = client.get(
        f"/api/design-workshop-access/grants/{workshop_id}", headers=_headers(world, "admin")
    )
    assert cards.status_code == 200, cards.text

    granted = decide("master", "GRANTED")
    assert granted.status_code == 200, granted.text
    assert granted.json()["status"] == "GRANTED"
    assert print_a_card("master").status_code == 201


LOCATION = {"latitude": 21.19, "longitude": 83.58, "state": "Odisha", "district": "Bargarh"}


def _fresh_aadhaar() -> str:
    import random

    from app.services.artisan_identity import verhoeff_ok

    stem = str(random.randint(2, 9)) + "".join(random.choices("0123456789", k=10))
    return next(stem + last for last in "0123456789" if verhoeff_ok(stem + last))


def _new_record_body(world: dict[str, Any], kind: str, workshop_id: str) -> dict[str, Any]:
    named = {"place": "Barpali", "artisanName": "Filed by the panel", "craftName": "Sambalpuri Ikat"}
    body = {
        "artisan": {
            "name": "Filed by the panel",
            "place": "Barpali",
            "aadhaarNumber": _fresh_aadhaar(),
            "dos": "Greet the master weaver first.",
            "donts": "Do not photograph the loom without asking.",
            "craftId": world["craft"],
            "location": LOCATION,
        },
        "product": {**named, "productName": "Ikat stole", "location": LOCATION},
        "process": {"name": "Warp tying", "productId": world["parentProduct"]},
        "tool": {**named, "toolkitName": "Pit loom", "location": LOCATION},
        "interview": {"title": "Sitting filed by the panel", "location": LOCATION},
        "questionnaire": {"title": "Form filed by the panel"},
    }[kind]
    return {**body, "designWorkshopId": workshop_id}


def _refile(world: dict[str, Any], kind: str, record_id: str, workshop_id: str | None, slug: str):
    return world["client"].patch(
        f"{RECORD_PATHS[kind]}/{record_id}",
        json={"designWorkshopId": workshop_id},
        headers=_headers(world, slug),
    )


def _filed_under(world: dict[str, Any], kind: str, workshop_id: str) -> set[str]:
    response = world["client"].get(
        RECORD_PATHS[kind],
        params={"designWorkshopId": workshop_id},
        headers=_headers(world, "master"),
    )
    assert response.status_code == 200, response.text
    return {item["id"] for item in response.json()["items"]}


@needs_db
@pytest.mark.parametrize("kind", list(RECORD_PATHS))
def test_a_post_holder_files_no_record_into_the_workshop_and_takes_none_out(world, kind):
    filing = world["filing"][kind]["refused"]
    held, free = filing["held"], filing["free"]
    assert _inspectors(world, held, ["admin"]).status_code == 200
    assert _officers(world, held, rd="ministry").status_code == 200
    as_inspector = posts.write_refusal({"INSPECTOR"})

    for record_id, workshop_id, what in (
        (filing["atHeld"], None, "unfile"),
        (filing["atHeld"], free, "move out"),
        (filing["atFree"], held, "move in"),
        (filing["loose"], held, "file a loose record in"),
    ):
        refused = _refile(world, kind, record_id, workshop_id, "admin")
        assert refused.status_code == 403, (what, refused.text)
        assert refused.json()["detail"] == as_inspector, what
    created = world["client"].post(
        RECORD_PATHS[kind],
        json=_new_record_body(world, kind, held),
        headers=_headers(world, "admin"),
    )
    assert created.status_code == 403, created.text
    assert created.json()["detail"] == as_inspector

    if kind == "questionnaire":
        copied = world["client"].post(
            f"{RECORD_PATHS[kind]}/{filing['atFree']}/reuse",
            json={"designWorkshopId": held},
            headers=_headers(world, "admin"),
        )
        assert copied.status_code == 403, copied.text
        assert copied.json()["detail"] == as_inspector
    else:
        director = _refile(world, kind, filing["atHeld"], None, "ministry")
        assert director.status_code == 403, director.text
        assert director.json()["detail"] == posts.write_refusal({"REGIONAL_DIRECTOR"})

    assert _filed_under(world, kind, held) == {filing["atHeld"]}, "a refused write landed"
    assert _filed_under(world, kind, free) == {filing["atFree"]}, "a refused write landed"


FIELD_EDITS: dict[str, dict[str, Any]] = {
    "artisan": {"place": "Sambalpur"},
    "product": {"place": "Sambalpur"},
    "process": {"notes": "Re-measured on the second visit."},
    "tool": {"place": "Sambalpur"},
    "interview": {"notes": "Re-measured on the second visit."},
    "questionnaire": {"title": "Renamed on the second visit"},
}


@needs_db
@pytest.mark.parametrize("kind", list(RECORD_PATHS))
def test_a_post_holder_edits_and_deletes_no_record_filed_under_their_workshop(world, kind):
    filing = world["filing"][kind]["edited"]
    held = filing["held"]
    client = world["client"]
    path = f"{RECORD_PATHS[kind]}/{filing['atHeld']}"
    assert _inspectors(world, held, ["admin"]).status_code == 200
    as_inspector = posts.write_refusal({"INSPECTOR"})
    admin = _headers(world, "admin")

    refused = [client.patch(path, json=FIELD_EDITS[kind], headers=admin)]
    if kind == "questionnaire":
        refused += [
            client.patch(path, json={"isActive": False}, headers=admin),
            client.post(f"{path}/sections", json={"title": "Added by its inspector"}, headers=admin),
            client.post(
                f"{path}/upload",
                files={"file": ("form.xlsx", b"never read", "application/octet-stream")},
                headers=admin,
            ),
        ]
    else:
        refused.append(client.delete(path, headers=admin))
    for response in refused:
        assert response.status_code == 403, response.text
        assert response.json()["detail"] == as_inspector
    seeded = {filing[name] for name in ("atHeld", "mergeHeld") if name in filing}
    assert _filed_under(world, kind, held) == seeded, "a refused write landed"

    next_door = client.patch(
        f"{RECORD_PATHS[kind]}/{filing['atFree']}", json=FIELD_EDITS[kind], headers=admin
    )
    assert next_door.status_code == 200, next_door.text
    by_master = client.patch(path, json=FIELD_EDITS[kind], headers=_headers(world, "master"))
    assert by_master.status_code == 200, by_master.text
    if kind != "questionnaire":
        loose = client.delete(f"{RECORD_PATHS[kind]}/{filing['loose']}", headers=admin)
        assert loose.status_code == 204, loose.text


@needs_db
def test_a_post_holder_merges_no_sitting_on_either_side_of_their_workshop(world):
    filing = world["filing"]["interview"]["edited"]
    assert _inspectors(world, filing["held"], ["admin"]).status_code == 200
    client = world["client"]

    def merge(source: str, target: str):
        return client.post(
            f"/api/questionnaire/interviews/{filing[source]}/merge-into/{filing[target]}",
            headers=_headers(world, "admin"),
        )

    for source, target in (
        ("mergeHeld", "atHeld"),
        ("mergeHeld", "mergeFree"),
        ("mergeFree", "mergeHeld"),
    ):
        refused = merge(source, target)
        assert refused.status_code == 403, (source, target, refused.text)
        assert refused.json()["detail"] == posts.write_refusal({"INSPECTOR"})
    assert _filed_under(world, "interview", filing["held"]) == {
        filing["atHeld"],
        filing["mergeHeld"],
    }, "a refused merge deleted a sitting"

    merged = merge("mergeFreeToo", "mergeFree")
    assert merged.status_code == 200, merged.text
    assert merged.json()["id"] == filing["mergeFree"]


@needs_db
def test_a_post_holder_changes_no_artisan_link_of_a_tool_filed_under_their_workshop(world):
    tools = world["filing"]["tool"]["edited"]
    artisan = world["filing"]["artisan"]["edited"]["atFree"]
    assert _inspectors(world, tools["held"], ["admin"]).status_code == 200
    client, admin = world["client"], _headers(world, "admin")

    for response in (
        client.post(
            f"/api/tools/{tools['atHeld']}/artisans", json={"artisanIds": [artisan]}, headers=admin
        ),
        client.delete(f"/api/tools/{tools['atHeld']}/artisans/{artisan}", headers=admin),
    ):
        assert response.status_code == 403, response.text
        assert response.json()["detail"] == posts.write_refusal({"INSPECTOR"})

    linked = client.post(
        f"/api/tools/{tools['atFree']}/artisans", json={"artisanIds": [artisan]}, headers=admin
    )
    assert linked.status_code == 200, linked.text
    assert [row["id"] for row in linked.json()] == [artisan]


@needs_db
def test_a_post_holder_changes_no_file_their_workshop_holds_by_any_door(world, monkeypatch):
    from app.api.routes import media as media_routes

    files = world["media"]
    held = files["held"]
    assert _inspectors(world, held, ["admin"]).status_code == 200
    assert _officers(world, held, rd="ministry").status_code == 200
    client, admin = world["client"], _headers(world, "admin")
    removed: list[str] = []
    monkeypatch.setattr(media_routes, "delete_object", removed.append)

    def relink(media: str, record: str, headers: dict[str, str]):
        return client.post(
            f"/api/media/{files[media]}/relink",
            json={"linkedRecordType": "artisan", "linkedRecordId": files[record]},
            headers=headers,
        )

    def decide(media: str, decision: str):
        return client.post(
            "/api/design-workshops/ocr/identity/retention",
            json={"mediaId": files[media], "decision": decision},
            headers=admin,
        )

    as_inspector = posts.write_refusal({"INSPECTOR"})
    for what, response in (
        *(
            (f"delete {name}", client.delete(f"/api/media/{files[name]}", headers=admin))
            for name in ("tagged", "staged", "rich", "filed", "onRecord")
        ),
        (
            "transcript",
            client.post(
                f"/api/media/{files['filed']}/transcript",
                json={"text": "Rewritten by its inspector."},
                headers=admin,
            ),
        ),
        (
            "refine",
            client.post(
                f"/api/media/{files['filed']}/refine-transcript",
                json={"translate": False},
                headers=admin,
            ),
        ),
        ("transcribe now", client.post(f"/api/media/{files['filed']}/transcribe-now", headers=admin)),
        ("keep the identity photograph", decide("tagged", "STORE")),
        ("discard the identity photograph", decide("staged", "DISCARD")),
        ("relink out of the workshop", relink("tagged", "unfiled", admin)),
        ("relink into the workshop", relink("freeTagged", "pictured", admin)),
    ):
        assert response.status_code == 403, (what, response.text)
        assert response.json()["detail"] == as_inspector, what

    own = client.delete(
        f"/api/media/{files['ministryOwn']}", headers=_headers(world, "ministry")
    )
    assert own.status_code == 403, own.text
    assert own.json()["detail"] == posts.write_refusal({"REGIONAL_DIRECTOR"})

    master = _headers(world, "master")
    for name in ("tagged", "staged", "rich", "filed", "onRecord", "ministryOwn", "freeTagged"):
        still = client.get(f"/api/media/{files[name]}", headers=master)
        assert still.status_code == 200, (name, still.text)
    assert client.get(f"/api/media/{files['tagged']}", headers=master).json()[
        "linkedRecordType"
    ] == "designWorkshop", "a refused relink moved the file"
    recording = client.get(f"/api/media/{files['filed']}", headers=master).json()
    assert recording["transcriptText"] == "As the artisan said it.", "a refused rewrite landed"
    assert recording["transcriptEditedById"] is None
    assert removed == [], "a refused delete reached object storage"

    rewritten = client.post(
        f"/api/media/{files['freeAudio']}/transcript",
        json={"text": "Corrected on the second visit."},
        headers=admin,
    )
    assert rewritten.status_code == 200, rewritten.text
    assert rewritten.json()["transcriptText"] == "Corrected on the second visit."
    assert relink("freeMoved", "unfiled", admin).status_code == 200
    kept = decide("freeKept", "STORE")
    assert kept.status_code == 200, kept.text
    assert kept.json()["retention"]["decision"] == "STORE"
    deleted = client.delete(f"/api/media/{files['freeDeleted']}", headers=admin)
    assert deleted.status_code == 204, deleted.text
    assert removed == [f"media/{_id(world, 'master')}/serve-as-{world['tag']}-free-deleted"]
    by_master = client.post(
        f"/api/media/{files['filed']}/transcript",
        json={"text": "Corrected by the master admin."},
        headers=master,
    )
    assert by_master.status_code == 200, by_master.text


@needs_db
def test_a_post_holder_who_scans_their_workshops_join_card_lands_provisional_and_spends_nothing(
    world,
):
    workshop_id = _open(world, "Join card while serving")
    client = world["client"]
    assert _inspectors(world, workshop_id, ["ministry"]).status_code == 200
    minted = client.post(
        "/api/design-workshop-access/grants",
        json={"recordId": workshop_id, "maxUses": 1},
        headers=_headers(world, "master"),
    )
    assert minted.status_code == 201, minted.text

    scanned = client.post(
        "/api/design-workshop-access/redemptions",
        json={"code": minted.json()["code"]},
        headers=_headers(world, "ministry"),
    )
    assert scanned.status_code == 200, scanned.text
    assert (scanned.json()["outcome"], scanned.json()["reason"]) == ("PROVISIONAL", "INELIGIBLE")
    assert "already been used" not in scanned.json()["detail"], scanned.json()["detail"]
    assert "the card was not used up" in scanned.json()["detail"]
    assert "inspector" not in scanned.json()["detail"]

    cards = client.get(
        f"/api/design-workshop-access/grants/{workshop_id}", headers=_headers(world, "master")
    )
    assert cards.status_code == 200, cards.text
    assert [card["usesConsumed"] for card in cards.json()["grants"]] == [0]
    viewers = client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, "master")
    )
    assert viewers.status_code == 200, viewers.text
    assert _id(world, "ministry") not in {row["userId"] for row in viewers.json()["viewers"]}


def _read_back(world: dict[str, Any], review_type: str, record_id: str) -> dict[str, Any]:
    path = "/api/media" if review_type == "media" else RECORD_PATHS[REVIEWED[review_type][0]]
    response = world["client"].get(f"{path}/{record_id}", headers=_headers(world, "master"))
    assert response.status_code == 200, response.text
    return response.json()


@needs_db
@pytest.mark.parametrize("review_type", list(REVIEWED))
def test_a_post_holder_rewrites_nothing_of_their_workshop_from_the_review_queue(world, review_type):
    doors = world["doors"]
    held, free = doors["held"], doors["free"]
    assert _inspectors(world, held, ["admin"]).status_code == 200
    client = world["client"]
    (field, value), = REVIEWED[review_type][1].items()
    at = doors[review_type]

    def edit(record_id: str, slug: str, fields: dict[str, Any]) -> Any:
        return client.post(
            f"/api/review/{review_type}/{record_id}/edit",
            json={"fields": fields, "note": "From the review queue."},
            headers=_headers(world, slug),
        )

    refused = edit(at["held"], "admin", {field: value})
    assert refused.status_code == 403, refused.text
    assert refused.json()["detail"] == posts.write_refusal({"INSPECTOR"})
    assert _read_back(world, review_type, at["held"])[field] != value, "a refused edit landed"

    next_door = edit(at["free"], "admin", {field: value})
    assert next_door.status_code == 200, next_door.text
    assert _read_back(world, review_type, at["free"])[field] == value
    by_master = edit(at["held"], "master", {field: value})
    assert by_master.status_code == 200, by_master.text
    assert _read_back(world, review_type, at["held"])[field] == value

    if review_type != "media":
        refiled = edit(at["free"], "master", {"designWorkshopId": held})
        assert refiled.status_code == 422, refiled.text
        assert "designWorkshopId" in refiled.json()["detail"]
        assert _read_back(world, review_type, at["free"])["designWorkshopId"] == free


@needs_db
def test_a_post_holder_uploads_no_new_file_into_their_workshop(world, monkeypatch):
    from app.api.routes import media as media_routes

    monkeypatch.setattr(media_routes, "head_object", lambda _key: None)
    doors = world["doors"]
    held, free = doors["held"], doors["free"]
    assert _inspectors(world, held, ["admin"]).status_code == 200
    as_inspector = posts.write_refusal({"INSPECTOR"})

    def complete(slug: str, label: str, **links: Any) -> Any:
        user_id = _id(world, slug)
        return world["client"].post(
            "/api/media/complete",
            json={
                "originalFilename": f"{label}.jpg",
                "mediaType": "IMAGE",
                "mimeType": "image/jpeg",
                "sizeBytes": 2048,
                "objectKey": f"media/{user_id}/serve-as-{world['tag']}-upload-{label}.jpg",
                **links,
            },
            headers=_headers(world, slug),
        )

    tagged = {"linkedRecordType": "designWorkshop", "linkedRecordId": held}
    on_record = {"linkedRecordType": "artisan", "linkedRecordId": doors["artisan"]["held"]}
    for label, links in (("tagged", tagged), ("on-record", on_record)):
        for attempt in (1, 2):
            refused = complete("admin", f"refused-{label}", **links)
            assert refused.status_code == 403, (label, attempt, refused.text)
            assert refused.json()["detail"] == as_inspector, (label, attempt)

    next_door = complete(
        "admin", "next-door", linkedRecordType="designWorkshop", linkedRecordId=free
    )
    assert next_door.status_code == 201, next_door.text
    by_master = complete("master", "by-master", **tagged)
    assert by_master.status_code == 201, by_master.text
    assert by_master.json()["linkedRecordId"] == held


@needs_db
def test_a_post_holder_requeues_no_transcription_of_their_workshops_recording(world):
    doors = world["doors"]
    assert _inspectors(world, doors["held"], ["admin"]).status_code == 200
    client = world["client"]

    def retry(place: str, slug: str) -> Any:
        return client.post(
            f"/api/media/jobs/{doors['jobs'][place]}/retry", headers=_headers(world, slug)
        )

    refused = retry("held", "admin")
    assert refused.status_code == 403, refused.text
    assert refused.json()["detail"] == posts.write_refusal({"INSPECTOR"})

    by_master = retry("held", "master")
    assert by_master.status_code == 200, by_master.text
    assert by_master.json()["status"] == "QUEUED", "the refused retry had already moved the job"
    next_door = retry("free", "admin")
    assert next_door.status_code == 200, next_door.text
    assert next_door.json()["status"] == "QUEUED"


def _unfiled(world: dict[str, Any], method: str, bucket: str, name: str, slug: str, **body: Any):
    path = f"/api/workshops/unmapped/{bucket}/{world['unfiled'][name]}"
    send = world["client"].delete if method == "DELETE" else world["client"].post
    kwargs: dict[str, Any] = {"headers": _headers(world, slug)}
    if body:
        kwargs["json"] = body
    return send(path, **kwargs)


def _crafts_workshop_of(world: dict[str, Any], bucket: str, name: str) -> str | None:
    path = {"media": "/api/media", "products": "/api/products", "artisans": "/api/artisans"}[bucket]
    response = world["client"].get(
        f"{path}/{world['unfiled'][name]}", headers=_headers(world, "master")
    )
    assert response.status_code == 200, (name, response.text)
    return response.json()["workshopId"]


@needs_db
def test_nobody_discards_from_the_unfiled_report_a_row_a_design_workshop_claims(world, monkeypatch):
    from app.services import workshop_inference

    held = world["unfiled"]["held"]
    assert _inspectors(world, held, ["admin"]).status_code == 200
    removed: list[str] = []
    monkeypatch.setattr(workshop_inference, "delete_object", removed.append)
    as_inspector = posts.write_refusal({"INSPECTOR"})
    claimed = (
        ("media", "tagged"),
        ("media", "taggedLower"),
        ("media", "filed"),
        ("media", "staged"),
        ("media", "onRecord"),
        ("artisans", "filedArtisan"),
        ("products", "filedProduct"),
    )
    for bucket, name in claimed:
        refused = _unfiled(world, "DELETE", bucket, name, "admin")
        assert refused.status_code == 403, (name, refused.text)
        assert refused.json()["detail"] == as_inspector, name
        for slug in ("opener", "master"):
            claimed_answer = _unfiled(world, "DELETE", bucket, name, slug)
            assert claimed_answer.status_code == 409, (name, slug, claimed_answer.text)
            detail = claimed_answer.json()["detail"]
            assert f"“{world['unfiled']['heldTitle']}”" in detail, (name, detail)
            assert "is not deleted from here" in detail and "Open the" in detail, detail
        assert _crafts_workshop_of(world, bucket, name) is None, f"{name} was deleted or moved"
    assert removed == [], "a refused discard reached object storage"

    gone = _unfiled(world, "DELETE", "media", "loose", "opener")
    assert gone.status_code == 200, gone.text
    assert gone.json()["mediaKept"] == 0
    assert removed == [f"media/{_id(world, 'master')}/serve-as-{world['tag']}-unfiled-loose"]
    by_the_holder = _unfiled(world, "DELETE", "products", "looseDiscard", "admin")
    assert by_the_holder.status_code == 200, by_the_holder.text


@needs_db
def test_a_post_holder_files_no_row_of_their_workshop_from_the_unfiled_report(world):
    unfiled = world["unfiled"]
    assert _inspectors(world, unfiled["held"], ["admin"]).status_code == 200
    target = {"workshopId": unfiled["crafts"]}
    for bucket, name in (("products", "filedProduct"), ("media", "staged"), ("media", "tagged")):
        refused = _unfiled(world, "POST", bucket, name, "admin", **target)
        assert refused.status_code == 403, (name, refused.text)
        assert refused.json()["detail"] == posts.write_refusal({"INSPECTOR"}), name
        assert _crafts_workshop_of(world, bucket, name) is None, f"a refused file of {name} landed"

    for name, slug in (("looseProductHolder", "admin"), ("looseProduct", "opener")):
        filed = _unfiled(world, "POST", "products", name, slug, **target)
        assert filed.status_code == 200, (name, filed.text)
        assert filed.json()["workshopId"] == unfiled["crafts"]
        assert _crafts_workshop_of(world, "products", name) == unfiled["crafts"]


@needs_db
def test_nobody_takes_themselves_off_an_inspection_or_oversight_post(world):
    workshop_id = _open(world, "Nobody takes themselves off")
    client, master = world["client"], _headers(world, "master")
    assert _inspectors(world, workshop_id, ["admin"]).status_code == 200
    assert _officers(world, workshop_id, ad="ministry", rd="master2").status_code == 200

    for response, post in (
        (_inspectors(world, workshop_id, [], as_slug="admin"), "INSPECTOR"),
        (_inspectors(world, workshop_id, ["inspector"], as_slug="admin"), "INSPECTOR"),
        (_officers(world, workshop_id, as_slug="ministry", ad=None), "ASSISTANT_DIRECTOR"),
        (_officers(world, workshop_id, as_slug="ministry", ad="ad"), "ASSISTANT_DIRECTOR"),
        (_officers(world, workshop_id, as_slug="master2", rd=None), "REGIONAL_DIRECTOR"),
        (_officers(world, workshop_id, as_slug="master2", rd="rd"), "REGIONAL_DIRECTOR"),
    ):
        assert response.status_code == 409, (post, response.text)
        assert response.json()["detail"] == posts.self_release_refusal({post}), post

    def panel() -> list[str]:
        response = client.get(
            f"/api/design-workshop-inspections/{workshop_id}/inspectors", headers=master
        )
        assert response.status_code == 200, response.text
        return [row["userId"] for row in response.json()["inspectors"]]

    def slots() -> dict[str, str]:
        response = client.get(f"/api/design-workshop-oversight/{workshop_id}", headers=master)
        assert response.status_code == 200, response.text
        return {row["capacity"]: row["userId"] for row in response.json()["oversight"]}

    assert panel() == [_id(world, "admin")], "a refused release took the inspector off"
    assert slots() == {
        "ASSISTANT_DIRECTOR": _id(world, "ministry"),
        "REGIONAL_DIRECTOR": _id(world, "master2"),
    }, "a refused release changed a slot"

    assert _inspectors(world, workshop_id, [], as_slug="ministry").status_code == 200
    assert panel() == []
    assert _officers(world, workshop_id, ad=None, rd=None).status_code == 200
    assert slots() == {}
