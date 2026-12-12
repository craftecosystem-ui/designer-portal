import inspect
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import needs_db

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.api.routes import design_workshops as routes
from app.services.report_builder import (
    WorkshopData,
    build_report,
    format_value,
)
from app.services.report_model import (
    CoverBlock,
    ImageRef,
    ReportMeta,
    runs_text,
)
from app.services.stage_schema import FieldSpec, FieldType


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _f(type: FieldType, **kw) -> FieldSpec:
    return FieldSpec(key="x", label="X", type=type, **kw)


@pytest.mark.parametrize("stored", ["nan", "inf", float("nan")])
def test_a_stored_non_finite_number_is_never_dressed_up_as_an_amount(stored):
    assert format_value(_f(FieldType.MONEY), stored) == str(stored)
    assert format_value(_f(FieldType.PERCENT), stored) == str(stored)
    assert format_value(_f(FieldType.DECIMAL), stored) == str(stored)


def test_media_never_prints_as_text():
    assert format_value(_f(FieldType.IMAGE), "cmshxj9id0001") == ""
    assert format_value(_f(FieldType.IMAGE_LIST), ["a", "b"]) == ""


def _meta(**kw) -> ReportMeta:
    base = {"title": "Workshop", "subtitle": "Cluster", "generated_at": "2026-08-07T00:00:00Z"}
    base.update(kw)
    return ReportMeta(**base)


def _data(**kw) -> WorkshopData:
    base = {"workshop_id": "w1", "title": "Workshop"}
    base.update(kw)
    return WorkshopData(**base)


def _resolver(media_id: str):
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/png")


def test_an_empty_workshop_still_produces_a_document():
    doc, warnings = build_report(_data(), "DCH_STANDARD", _resolver, meta=_meta())
    assert any(isinstance(b, CoverBlock) for b in doc.blocks)
    assert warnings


def test_an_unresolvable_photo_is_skipped_not_fatal():
    doc, _w = build_report(
        _data(
            collections={
                "SKETCH_DEVELOPMENT": {
                    "sketch": [{"sketchNo": "SK-01", "name": "Runner", "image": "missing"}]
                }
            }
        ),
        "DCH_STANDARD",
        lambda _id: None,
        meta=_meta(),
    )
    assert doc.images == ()


def _all_text(doc) -> str:
    from app.services.report_model import (
        BulletListBlock,
        CoverBlock,
        KeyValueBlock,
        MetricRowBlock,
        TableBlock,
    )

    out: list[str] = []
    for block in doc.blocks:
        out.append(runs_text(getattr(block, "runs", ()) or ()))
        if isinstance(block, TableBlock):
            out += [c.header for c in block.columns]
            for row in block.rows:
                out += [runs_text(cell) for cell in row]
            for cell in block.total_row or ():
                out.append(runs_text(cell))
        elif isinstance(block, KeyValueBlock):
            for label, value in block.pairs:
                out += [label, runs_text(value)]
        elif isinstance(block, BulletListBlock):
            out += [runs_text(item) for item in block.items]
        elif isinstance(block, MetricRowBlock):
            for label, value, unit in block.metrics:
                out += [label, value, unit]
        elif isinstance(block, CoverBlock):
            out += [block.title, block.subtitle]
            for label, value in block.info_rows:
                out += [label, value]
    return " | ".join(out)


@pytest.mark.parametrize(
    ("stage_key", "entity_key", "row"),
    [
        (
            "SKETCH_DEVELOPMENT",
            "sketch",
            {
                "sketchNo": "SK-01",
                "name": "Pasapalli runner",
                "category": "TABLE_LINEN",
                "expectedPrice": "1900.00",
                "intendedUse": "Home dining",
                "designerNotes": "Repeat reduced from 12 cm to 8 cm.",
            },
        ),
        (
            "WORKSHOP_PLAN_PARTICIPANTS_OPENING",
            "participant",
            {
                "serialNo": 1,
                "name": "Bhikari Meher",
                "specialisation": "Tie-and-dye",
                "experienceYears": 28,
                "isMasterCraftsperson": True,
                "village": "Barpali",
                "artisanCardNo": "OD/BGH/1188",
            },
        ),
        (
            "PROTOTYPE_DEVELOPMENT",
            "prototype",
            {
                "prototypeCode": "PR-01",
                "name": "Table runner",
                "sketchRef": "SK-01",
                "artisanRef": "Bhikari Meher",
                "materials": ["Cotton"],
                "makingTimeDays": 5.5,
                "processSummary": "Tied over three days.",
            },
        ),
    ],
)
def test_no_presentation_silently_drops_a_filled_field(stage_key, entity_key, row):
    from app.services.stage_schema import ReportRole, all_entities

    entity = next(e for _s, e in all_entities() if e.key == entity_key)
    doc, _warnings = build_report(
        _data(collections={stage_key: {entity_key: [row]}}),
        "DETAILED_TECHNICAL",
        _resolver,
        meta=_meta(),
    )
    text = _all_text(doc)

    for spec in entity.fields:
        if spec.key not in row or spec.report_role is ReportRole.HIDDEN or spec.caption_for:
            continue
        expected = format_value(spec, row[spec.key])
        if not expected:
            continue
        assert expected in text, (
            f"{entity_key}.{spec.key} ({spec.report_role.value}) was filled in as "
            f"{expected!r} and appears nowhere in the report"
        )


def _header(warnings):
    from app.api.routes.design_workshops import _warnings_header

    return _warnings_header(warnings)


def test_non_ascii_is_replaced_rather_than_raising_inside_starlette():
    header = _header(["Craft ସମ୍ବଲପୁରୀ has no cost sheet."])
    assert header.isascii()
    assert "has no cost sheet." in header


def _routes():
    from app.api.routes import design_workshops as routes

    return routes


def test_no_column_is_both_writable_and_refused():
    routes = _routes()
    writable = set(routes._HEADER_TEXT_COLUMNS) | set(routes._HEADER_DATE_COLUMNS)
    assert writable.isdisjoint(routes._NEVER_PATCHABLE)
    assert writable >= routes._HEADER_REQUIRED_COLUMNS


def test_a_header_patch_cannot_make_a_decision_edge():
    from app.schemas import design_workshop_review_loop as loop

    routes = _routes()
    assert "design_workshop_review_loop" in inspect.getsource(routes.update_design_workshop), (
        "the PATCH handler no longer consults the transition graph; any status may follow any other "
        "again, which is the state this repository was in before 2026-09-13"
    )
    for current, nxt in loop.DECISION_EDGES:
        assert loop.transition_refusal(current, nxt), f"{current} -> {nxt} is patchable"


def test_a_header_patch_cannot_archive_an_approved_report():
    from app.schemas import design_workshop_review_loop as loop

    refusal = loop.transition_refusal("APPROVED", "ARCHIVED")
    assert refusal, "an approved report can be archived by a header edit again"
    assert "hand-on" in refusal and "revise" in refusal


def test_a_field_the_body_never_mentions_is_not_in_the_write_at_all():
    assert _routes()._header_patch_data({"title": "Renamed"}) == {"title": "Renamed"}


def test_an_explicit_null_survives_all_the_way_to_the_write():
    assert _routes()._header_patch_data({"notes": None}) == {"notes": None}


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_emptying_a_not_null_column_is_a_422_naming_it_and_never_a_500(blank):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as raised:
        _routes()._header_patch_data({"title": blank})
    assert raised.value.status_code == 422
    assert "title" in str(raised.value.detail)


def test_the_immutable_refusal_names_every_field_it_objected_to_not_the_first():
    import pydantic

    routes = _routes()
    with pytest.raises(pydantic.ValidationError) as raised:
        routes.DesignWorkshopPatch.model_validate(
            {"title": "Fine", "designerName": "Somebody Else", "workshopCode": "DCH/2026/017"}
        )
    message = str(raised.value)
    assert "designerName" in message
    assert "workshopCode" in message
    assert "stage 1" in message

    with pytest.raises(pydantic.ValidationError) as typo:
        routes.DesignWorkshopPatch.model_validate({"crafName": "Ikat"})
    assert typo.value.errors()[0]["type"] == "extra_forbidden"


PASSWORD = "dw-header-edit-password"

HEADER_ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("admin", "ADMIN", "Header Admin"),
    ("designer", "DESIGNER", "Rekha Sahu"),
    ("stranger", "DESIGNER", "Unrelated Designer"),
    ("professor", "PROFESSOR", "Senior Professor"),
)

PROFILE_AT_CREATE = {"displayName": "Rekha Sahu", "institution": "NIFT Bhubaneswar"}
@pytest.fixture(scope="module")
async def header_world():
    from fastapi.testclient import TestClient

    from app.core.db import db
    from app.core.security import hash_password
    from app.main import app

    stamp = uuid.uuid4().hex[:8]

    def address(slug: str) -> str:
        return f"dwheader-{slug}-{stamp}@example.org"

    people: dict[str, Any] = {}
    await db.connect()
    try:
        for slug, role, name in HEADER_ACCOUNTS:
            people[slug] = await db.user.create(
                data={
                    "email": address(slug),
                    "name": name,
                    "role": role,
                    "passwordHash": hash_password(PASSWORD),
                }
            )
        await db.designerroster.create(
            data={
                "email": address("designer"),
                "fullName": PROFILE_AT_CREATE["displayName"],
                "institution": PROFILE_AT_CREATE["institution"],
                "isActive": True,
                "addedById": people["admin"].id,
            }
        )
        await db.designerprofile.create(data={"userId": people["designer"].id, **PROFILE_AT_CREATE})
        granted = await db.designworkshop.create(
            data={
                "title": f"Granted workshop {stamp}",
                "templateId": "DCH_STANDARD",
                "status": "DRAFT",
                "createdById": people["admin"].id,
            }
        )
        for slug in ("designer", "professor"):
            await db.designworkshopviewer.create(
                data={
                    "designWorkshopId": granted.id,
                    "userId": people[slug].id,
                    "grantedById": people["admin"].id,
                }
            )
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "people": people,
            "address": address,
            "stamp": stamp,
            "granted_workshop": granted.id,
        }


def _auth(world: dict[str, Any], slug: str) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(world['people'][slug].id)}"}


def _new_workshop(world: dict[str, Any], **body: Any) -> dict[str, Any]:
    response = world["client"].post(
        "/api/design-workshops",
        json={"title": f"Header test {uuid.uuid4().hex[:8]}", **body},
        headers=_auth(world, "admin"),
    )
    assert response.status_code == 201, response.text
    return response.json()


@needs_db
@pytest.mark.anyio
def test_an_edit_writes_what_it_names_and_leaves_everything_else_alone(header_world):
    created = _new_workshop(header_world, craftName="Ikat", clusterName="Barpali", notes="Day one.")
    response = header_world["client"].patch(
        f"/api/design-workshops/{created['id']}",
        json={"title": "Ikat, second sitting", "notes": "Day two."},
        headers=_auth(header_world, "admin"),
    )
    assert response.status_code == 200, response.text
    after = response.json()
    assert after["title"] == "Ikat, second sitting"
    assert after["notes"] == "Day two."
    assert after["craftName"] == "Ikat"
    assert after["clusterName"] == "Barpali"
    assert after["status"] == created["status"]
    assert after["createdById"] == created["createdById"]
    reread = header_world["client"].get(
        f"/api/design-workshops/{created['id']}", headers=_auth(header_world, "admin")
    )
    assert reread.status_code == 200, reread.text
    assert {key: reread.json()[key] for key in after} == after


@needs_db
@pytest.mark.anyio
def test_an_explicit_null_clears_the_stored_value_and_a_missing_key_does_not(header_world):
    created = _new_workshop(header_world, notes="Delete me.", craftName="Ikat")
    cleared = header_world["client"].patch(
        f"/api/design-workshops/{created['id']}",
        json={"notes": None, "craftName": ""},
        headers=_auth(header_world, "admin"),
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["notes"] is None
    assert cleared.json()["craftName"] is None

    untouched = header_world["client"].patch(
        f"/api/design-workshops/{created['id']}",
        json={"title": "Renamed once more"},
        headers=_auth(header_world, "admin"),
    )
    assert untouched.status_code == 200, untouched.text
    assert untouched.json()["notes"] is None
    assert untouched.json()["title"] == "Renamed once more"


@needs_db
@pytest.mark.anyio
def test_an_immutable_field_is_refused_by_name_and_nothing_beside_it_is_written(header_world):
    created = _new_workshop(header_world)
    refused = header_world["client"].patch(
        f"/api/design-workshops/{created['id']}",
        json={"title": "Should not land", "designerName": "Somebody Else"},
        headers=_auth(header_world, "admin"),
    )
    assert refused.status_code == 422, refused.text
    assert "designerName" in refused.text
    assert "stage 1" in refused.text

    after = header_world["client"].get(
        f"/api/design-workshops/{created['id']}", headers=_auth(header_world, "admin")
    )
    assert after.json()["title"] == created["title"]

    team = header_world["client"].patch(
        f"/api/design-workshops/{created['id']}",
        json={"designerUserIds": [header_world["people"]["designer"].id]},
        headers=_auth(header_world, "admin"),
    )
    assert team.status_code == 422, team.text
    assert "visibility settings" in team.text


@needs_db
@pytest.mark.anyio
def test_a_viewer_grant_is_not_permission_to_edit_and_a_stranger_is_told_nothing(header_world):
    workshop_id = header_world["granted_workshop"]
    body = {"title": "Edited by somebody"}

    professor = header_world["client"].patch(
        f"/api/design-workshops/{workshop_id}", json=body, headers=_auth(header_world, "professor")
    )
    assert professor.status_code == 403, professor.text
    assert "Designer access" in professor.text

    stranger = header_world["client"].patch(
        f"/api/design-workshops/{workshop_id}", json=body, headers=_auth(header_world, "stranger")
    )
    assert stranger.status_code == 404, stranger.text
    assert "Record not found" in stranger.text

    designer = header_world["client"].patch(
        f"/api/design-workshops/{workshop_id}",
        json={"title": "Edited by the granted designer"},
        headers=_auth(header_world, "designer"),
    )
    assert designer.status_code == 200, designer.text
    assert designer.json()["title"] == "Edited by the granted designer"


def _dw_row(rid: str, *, created_at: datetime | None = None) -> Any:
    return SimpleNamespace(
        id=rid,
        title=f"Workshop {rid}",
        templateId="default",
        status="DRAFT",
        workshopCode=None,
        workshopKind=None,
        scheme=None,
        craftName=None,
        clusterName=None,
        state=None,
        district=None,
        venue=None,
        startDate=None,
        endDate=None,
        designerName=None,
        implementingAgency=None,
        sponsor=None,
        notes=None,
        workshopId=None,
        createdById="u-admin",
        createdAt=created_at,
        updatedAt=None,
        deletedAt=None,
        deletedById=None,
        dictationConsent="NOT_RECORDED",
        dictationConsentAt=None,
        dictationConsentById=None,
        reviewNotes=None,
        reviewedById=None,
        reviewedAt=None,
        submissionRound=0,
    )


class _TiedDesignWorkshopTable:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.reads = 0
        self.finds: list[dict[str, Any]] = []
        self.counts: list[dict[str, Any]] = []

    async def count(self, where: dict[str, Any]) -> int:
        self.counts.append(where)
        return len(self.rows)

    async def find_many(self, **kwargs: Any) -> list[Any]:
        self.finds.append(kwargs)
        order = kwargs["order"]
        clauses = order if isinstance(order, list) else [order]
        if any("id" in clause for clause in clauses):
            ordered = self.rows
        else:
            self.reads += 1
            ordered = list(reversed(self.rows)) if self.reads % 2 == 0 else list(self.rows)
        skip = kwargs.get("skip") or 0
        take = kwargs.get("take")
        return ordered[skip : skip + take] if take else ordered


async def test_a_paged_walk_does_not_repeat_or_skip_a_row_that_ties_on_the_sort_key(monkeypatch):
    shared = datetime(2026, 8, 1, 9, 0, tzinfo=UTC)
    fake = _TiedDesignWorkshopTable(
        [_dw_row("w1", created_at=shared), _dw_row("w2", created_at=shared)]
    )
    monkeypatch.setattr(routes, "db", SimpleNamespace(designworkshop=fake))
    admin = SimpleNamespace(id="u-admin", email="admin@example.test", role="ADMIN")

    page_one = await routes.list_design_workshops(page=1, pageSize=1, current_user=admin)
    page_two = await routes.list_design_workshops(page=2, pageSize=1, current_user=admin)

    walked = [item["id"] for item in page_one["items"]] + [item["id"] for item in page_two["items"]]
    assert sorted(walked) == ["w1", "w2"], (
        f"the walk saw {walked!r} — a tie must not let one row surface twice while the other never does"
    )
    assert fake.finds[0]["order"] == [{"createdAt": "desc"}, {"id": "desc"}]


@needs_db
@pytest.mark.anyio
def test_an_oversized_page_size_is_refused_rather_than_clamped(header_world):
    refused = header_world["client"].get(
        "/api/design-workshops", params={"pageSize": 500}, headers=_auth(header_world, "admin")
    )
    assert refused.status_code == 422

    at_the_ceiling = header_world["client"].get(
        "/api/design-workshops", params={"pageSize": 100}, headers=_auth(header_world, "admin")
    )
    assert at_the_ceiling.status_code == 200, at_the_ceiling.text
