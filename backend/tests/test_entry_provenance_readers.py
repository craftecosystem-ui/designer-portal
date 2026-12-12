import tokenize
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.api.routes import (
    data_browser as browser,
    design_workshop_approvals as approval_routes,
    design_workshop_inspections as inspections,
    design_workshop_oversight as oversight_routes,
    design_workshops as routes,
)
from app.services import (
    design_ratings as dr,
    design_workshop_data as dwdata,
    entry_provenance as ep,
)

ASHA = SimpleNamespace(id="usr_asha", name="Asha Patel", role="DESIGNER")
MEENA = SimpleNamespace(id="usr_meena", name="Meena Iyer", role="RESEARCHER")
ADMIN = SimpleNamespace(id="usr_admin", name="Root", role="MASTER_ADMIN")
INSPECTOR = SimpleNamespace(id="usr_ravi", name="Ravi Nair", role="INSPECTOR")

DIRECTOR = SimpleNamespace(id="usr_devi", name="Devi Menon", role="REGIONAL_DIRECTOR")

STAMPS = {
    "name": {
        "by": MEENA.id, "byName": None, "at": "2026-03-01T09:00:00+00:00",
        "source": ep.SOURCE_REFERENCE, "refModel": "Artisan", "refId": "art_1", "refKey": "name",
    },
    "phone": {
        "by": ASHA.id, "byName": ASHA.name, "at": "2026-03-08T15:30:00+00:00",
        "source": ep.SOURCE_DESIGNER,
    },
}

SINGLETON_STAGE = "WORKSHOP_SETUP"
COLLECTION_STAGE = "WORKSHOP_PLAN_PARTICIPANTS_OPENING"
def _row(entry_id, stage, entity, data, stamps, ordinal=0):
    return SimpleNamespace(
        id=entry_id, stageKey=stage, entityKey=entity, ordinal=ordinal,
        data=dict(data), fieldProvenance=dict(stamps), clientKey=None,
        createdById=ASHA.id, deletedAt=None,
        createdAt=datetime(2026, 3, 1, tzinfo=UTC), updatedAt=datetime(2026, 3, 8, tzinfo=UTC),
    )


def _entries():
    return [
        _row("ent_setup", SINGLETON_STAGE, "workshopSetup", {"venue": "Barpali"},
             {"venue": STAMPS["phone"]}),
        _row("ent_p1", COLLECTION_STAGE, "participant",
             {"name": "Sita Devi", "phone": "9000011111"}, STAMPS, ordinal=0),
        _row("ent_p2", COLLECTION_STAGE, "participant",
             {"name": "Kamla Bai"}, {"name": STAMPS["name"]}, ordinal=1),
    ]


class _Users:
    def __init__(self):
        self.calls: list[list[str]] = []

    async def find_many(self, where=None):
        self.calls.append(sorted(where["id"]["in"]))
        return [SimpleNamespace(id=MEENA.id, name=MEENA.name)]


def _quiet_review_aids(monkeypatch):
    from app.services import design_workshop_review_aids as aids

    async def _register(*_a, **_k):
        return [], False

    async def _empty(*_a, **_k):
        return []

    async def _edits(*_a, **_k):
        return {}

    monkeypatch.setattr(aids, "annotated_register", _register)
    monkeypatch.setattr(aids, "clearance_rows", _empty)
    monkeypatch.setattr(aids, "snapshot_list", _empty)
    monkeypatch.setattr(aids, "stage_edit_times", _edits)


async def _no_feedback(*_a, **_k):
    return ([], False)


async def _no_decisions(*_a, **_k):
    return []


@pytest.fixture
def reader(monkeypatch):
    users = _Users()
    entries = _entries()
    monkeypatch.setattr("app.core.db.db", SimpleNamespace(user=users))

    async def _load(*_a, **_k):
        return SimpleNamespace(id="dw_1", title="Bagru 2026", deletedAt=None)

    async def _rows(_workshop_id, *, stage_key=None):
        return [r for r in entries if stage_key is None or r.stageKey == stage_key]

    async def _definition(*_a, **_k):
        return SimpleNamespace(version="v1", sections=(), fields_by_stage={}, fields=())

    async def _transcripts(*_a, **_k):
        return {}

    monkeypatch.setattr(routes, "load_workshop_or_404", _load)
    monkeypatch.setattr(routes, "entry_rows", _rows)
    monkeypatch.setattr(routes, "load_custom_definition_or_empty", _definition)
    monkeypatch.setattr(routes, "_transcripts_payload", _transcripts)
    monkeypatch.setattr(routes, "workshop_summary", lambda record: {"id": record.id})
    monkeypatch.setattr(routes, "workshop_completeness", lambda *_a, **_k: {})
    monkeypatch.setattr(routes, "_inspection_feedback_payload", _no_feedback)
    monkeypatch.setattr(routes.design_workshop_approvals, "decision_history", _no_decisions)
    return SimpleNamespace(users=users, entries=entries)


async def test_a_designer_is_refused_the_cross_record_view_with_a_sentence(reader):
    with pytest.raises(HTTPException) as exc:
        await routes.workshop_provenance("dw_1", current_user=ASHA)
    assert exc.value.status_code == 403
    assert "master admin" in exc.value.detail
    assert exc.value.detail.strip().endswith(".")


SKETCH_DATA = {
    "sketchNo": "SK-07",
    "name": "Kalamkari tote",
    "targetMarket": "Urban gifting",
    "materials": ["Indigo cotton"],
    dr.POOL_OPENS_WHEN_FIELD: "2026-05-04",
}

NOT_THE_LABEL = ("Urban gifting", "Indigo cotton")

def test_no_stage_entry_field_and_no_identity_reaches_the_ranked_payload():
    subject = dr.RatingSubject(
        entry_id="ent_sk1", entity_key="sketch", workshop_id="dw_1", pool_open=True,
        label=SKETCH_DATA["name"], ordinal=3, author_id=ASHA.id, workshop_author_id=MEENA.id,
    )
    payload = dr.ranked_payload(dr.rank([subject], [])[0], mine=None, show_ordinal=True)
    assert set(payload) == {
        "subjectId", "entityKey", "label", "workshopId", "score", "ratingCount",
        "defaultPosition", "placedPosition", "myRating", "ordinal",
    }
    served = repr(payload)
    for value in NOT_THE_LABEL:
        assert value not in served, f"{value!r} reached a pool reader with no provenance"
    assert ASHA.id not in served and MEENA.id not in served
    assert "provenance" not in served and "byName" not in served


@pytest.fixture
def inspection(reader, monkeypatch):
    reference = {
        "by": MEENA.id, "byName": None, "at": "2026-03-01T09:00:00+00:00",
        "source": ep.SOURCE_REFERENCE, "refModel": "Artisan", "refId": "art_1", "refKey": "name",
    }
    designer = {
        "by": ASHA.id, "byName": ASHA.name, "at": "2026-03-08T15:30:00+00:00",
        "source": ep.SOURCE_DESIGNER,
    }
    fresh = [
        _row("ent_setup", SINGLETON_STAGE, "workshopSetup", {"venue": "Barpali"},
             {"venue": dict(designer)}),
        _row("ent_p1", COLLECTION_STAGE, "participant",
             {"name": "Sita Devi", "phone": "9000011111"},
             {"name": dict(reference), "phone": dict(designer)}, ordinal=0),
        _row("ent_p2", COLLECTION_STAGE, "participant",
             {"name": "Kamla Bai"}, {"name": dict(reference)}, ordinal=1),
    ]

    async def _load(*_a, **_k):
        return SimpleNamespace(id="dw_1", title="Bagru 2026", deletedAt=None)

    async def _rows(_workshop_id, *, stage_key=None):
        return [r for r in fresh if stage_key is None or r.stageKey == stage_key]

    async def _definition(*_a, **_k):
        return SimpleNamespace(version="v1", sections=(), fields_by_stage={}, fields=())

    monkeypatch.setattr(inspections, "load_inspectable_workshop_or_404", _load)
    monkeypatch.setattr(inspections, "entry_rows", _rows)
    monkeypatch.setattr(inspections, "load_definition_or_empty", _definition)
    monkeypatch.setattr(inspections, "workshop_summary", lambda record: {"id": record.id})
    monkeypatch.setattr(inspections, "workshop_completeness", lambda *_a, **_k: {})
    _quiet_review_aids(monkeypatch)
    return reader


async def test_the_inspector_read_says_on_the_wire_that_it_is_read_only(inspection):
    out = await inspections.read_workshop_under_inspection("dw_1", current_user=INSPECTOR)
    assert out["readOnly"] is True


def _dw_row_keys():
    keys = {column.key for column in dwdata.WORKSHOP_IDENTITY_COLUMNS}
    keys |= {"entry.id", "entry.ordinal"}
    for table in dwdata.tables():
        keys |= {column.key for column in table.columns}
    return keys


def test_the_data_browser_attributes_no_stage_field_to_anybody():
    stage = next(s for s in dwdata.stages() if s.entities)
    entity = stage.entities[0]
    field = entity.fields[0]
    entry = SimpleNamespace(
        id="ent_1",
        entityKey=entity.key,
        ordinal=0,
        data={field.key: "a value"},
        fieldProvenance={field.key: {"by": ASHA.id, "byName": ASHA.name, "source": "designer"}},
    )
    record = SimpleNamespace(id="dw_1", title="Bagru 2026")

    grouped, _unknown = dwdata.flatten(record, [entry])
    row = grouped[entity.key][0]

    assert set(row) <= _dw_row_keys(), (
        "a flattened row grew a column outside the registry and the workshop identity — if it is an "
        "author, this reader is no longer exempt and owes `entry_provenance` (see Reader 9 above)"
    )
    for key in row:
        assert "provenance" not in key.lower(), key
    assert ASHA.id not in " ".join(row.values())
    assert ASHA.name not in " ".join(row.values())


def test_the_design_workshop_sheets_carry_no_author_column():
    stage = next(s for s in dwdata.stages() if s.entities)
    entity = stage.entities[0]
    field = entity.fields[0]
    data = {key: [] for key in browser._REPORT_KEYS}
    data["designWorkshops"] = [
        SimpleNamespace(id="dw_1", title="Bagru 2026", workshopCode="DW-1")
    ]
    data["dwEntries"] = [
        SimpleNamespace(
            id="ent_1",
            designWorkshopId="dw_1",
            entityKey=entity.key,
            ordinal=0,
            data={field.key: "a value"},
            fieldProvenance={field.key: {"by": ASHA.id, "byName": ASHA.name}},
        )
    ]

    banned = {"author", "recorded by", "written by", "provenance", "by name", "byname"}
    for sheet in browser._dw_sheets(data):
        for column in sheet["columns"]:
            assert str(column).strip().lower() not in banned, (
                f"sheet {sheet['name']!r} has an authorship column {column!r} — see Reader 9"
            )
        for row in sheet["rows"]:
            joined = " ".join(str(cell) for cell in row)
            assert ASHA.id not in joined and ASHA.name not in joined


_PROSE_TOKENS = {tokenize.COMMENT, tokenize.STRING} | {
    getattr(tokenize, name)
    for name in ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END")
    if hasattr(tokenize, name)
}


def _module_code(relative: str) -> str:
    return _blanked_code(Path(__file__).resolve().parents[1] / relative)


def _module_source(relative: str) -> str:
    return (Path(__file__).resolve().parents[1] / relative).read_text(encoding="utf-8").lower()


def test_the_dataset_archive_attributes_no_stage_field_to_anybody():
    source = _module_source("app/api/routes/export.py")
    assert "fieldprovenance" not in source, (
        "export.py names the provenance stamp. A dataset archive naming who recorded each answer is "
        "a reasonable thing to want, and it is no longer exempt - see Readers 9 to 11 above for what "
        "such a change owes."
    )
    assert "resolve_display_names" not in source, (
        "export.py resolves author display names, so this reader is no longer exempt - see Readers 9 "
        "to 11 above."
    )


def test_the_search_bucket_reads_no_stage_ROW_and_so_can_name_nobody():
    code = _module_code("app/api/routes/search.py")
    assert "db.dwstageentry.group_by" in code, (
        "search.py no longer groups the stage hits. A reader that takes ROWS can see `data` and "
        "`fieldProvenance`, and is no longer exempt - see Readers 9 to 11 above."
    )
    assert "db.dwstageentry.find_many" not in code, (
        "search.py reads whole stage rows. Besides the provenance question, that pulls the largest "
        "JSON column in the schema across the wire to look at two of its columns - the route's own "
        "comment argues against exactly this."
    )
    assert "fieldprovenance" not in _module_source("app/api/routes/search.py"), (
        "search.py names the provenance stamp and is no longer exempt - see Readers 9 to 11 above."
    )


@pytest.fixture
def supervision(reader, monkeypatch):
    reference = {
        "by": MEENA.id, "byName": None, "at": "2026-03-01T09:00:00+00:00",
        "source": ep.SOURCE_REFERENCE, "refModel": "Artisan", "refId": "art_1", "refKey": "name",
    }
    designer = {
        "by": ASHA.id, "byName": ASHA.name, "at": "2026-03-08T15:30:00+00:00",
        "source": ep.SOURCE_DESIGNER,
    }
    fresh = [
        _row("ent_setup", SINGLETON_STAGE, "workshopSetup", {"venue": "Barpali"},
             {"venue": dict(designer)}),
        _row("ent_p1", COLLECTION_STAGE, "participant",
             {"name": "Sita Devi", "phone": "9000011111"},
             {"name": dict(reference), "phone": dict(designer)}, ordinal=0),
        _row("ent_p2", COLLECTION_STAGE, "participant",
             {"name": "Kamla Bai"}, {"name": dict(reference)}, ordinal=1),
    ]

    async def _load(*_a, **_k):
        return SimpleNamespace(id="dw_1", title="Bagru 2026", deletedAt=None)

    async def _rows(_workshop_id, *, stage_key=None):
        return [r for r in fresh if stage_key is None or r.stageKey == stage_key]

    async def _definition(*_a, **_k):
        return SimpleNamespace(version="v1", sections=(), fields_by_stage={}, fields=())

    async def _oversight_rows(*_a, **_k):
        return []

    monkeypatch.setattr(oversight_routes.oversight, "load_overseen_workshop_or_404", _load)
    monkeypatch.setattr(oversight_routes.oversight, "oversight_rows", _oversight_rows)
    monkeypatch.setattr(oversight_routes, "entry_rows", _rows)
    monkeypatch.setattr(oversight_routes, "load_definition_or_empty", _definition)
    monkeypatch.setattr(oversight_routes, "workshop_summary", lambda record: {"id": record.id})
    monkeypatch.setattr(oversight_routes, "workshop_completeness", lambda *_a, **_k: {})
    monkeypatch.setattr(oversight_routes.design_workshop_approvals, "decision_history", _no_decisions)
    monkeypatch.setattr(oversight_routes, "inspector_rows", _oversight_rows)
    _quiet_review_aids(monkeypatch)
    return SimpleNamespace(users=reader.users, entries=fresh)


@pytest.fixture
def sign_off(supervision, monkeypatch):
    async def _load(*_a, **_k):
        return SimpleNamespace(id="dw_1", title="Bagru 2026", deletedAt=None, status="PRE_SUBMISSION",
                               handedOnAt=None)

    async def _rows(_workshop_id, *, stage_key=None):
        return [r for r in supervision.entries if stage_key is None or r.stageKey == stage_key]

    async def _definition(*_a, **_k):
        return SimpleNamespace(version="v1", sections=(), fields_by_stage={}, fields=())

    async def _empty(*_a, **_k):
        return []

    async def _none(*_a, **_k):
        return None

    async def _names(*_a, **_k):
        return {"approvedByName": None, "approvedByRole": None, "handedOnByName": None}

    monkeypatch.setattr(approval_routes.approvals, "load_approvable_workshop_or_404", _load)
    monkeypatch.setattr(approval_routes.approvals, "decision_history", _empty)
    monkeypatch.setattr(approval_routes.approvals, "approval_names", _names)
    monkeypatch.setattr(approval_routes.approvals, "latest_export", _none)
    monkeypatch.setattr(approval_routes.report_delivery, "delivery_view", _none)
    monkeypatch.setattr(approval_routes.posts, "decision_refusal", _none)
    monkeypatch.setattr(approval_routes.oversight, "oversight_rows", _empty)
    monkeypatch.setattr(approval_routes, "inspector_rows", _empty)
    monkeypatch.setattr(approval_routes, "_inspection_feedback_payload", _no_feedback)
    monkeypatch.setattr(approval_routes.report_delivery, "delivery_view", _none)
    _quiet_review_aids(monkeypatch)
    monkeypatch.setattr(approval_routes, "entry_rows", _rows)
    monkeypatch.setattr(approval_routes, "load_definition_or_empty", _definition)
    monkeypatch.setattr(approval_routes, "workshop_summary", lambda record: {"id": record.id})
    monkeypatch.setattr(approval_routes, "workshop_completeness", lambda *_a, **_k: {})
    return supervision


async def test_the_approving_authoritys_read_says_it_is_read_only(sign_off):
    out = await approval_routes.read_report_to_approve("dw_1", current_user=ADMIN)
    assert out["readOnly"] is True
    assert out["mayRecordFeedback"] is False


async def test_the_officer_supervision_read_says_on_the_wire_that_it_is_read_only(supervision):
    out = await oversight_routes.read_overseen_workshop("dw_1", current_user=DIRECTOR)
    assert out["readOnly"] is True


def _blanked_code(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    line_starts, offset = [], 0
    for line in text.splitlines(keepends=True):
        line_starts.append(offset)
        offset += len(line)
    chars = list(text)
    with open(path, "rb") as handle:
        for token in tokenize.tokenize(handle.readline):
            if token.type not in _PROSE_TOKENS:
                continue
            (start_row, start_col), (end_row, end_col) = token.start, token.end
            if start_row - 1 >= len(line_starts) or end_row - 1 >= len(line_starts):
                continue
            start = line_starts[start_row - 1] + start_col
            end = min(line_starts[end_row - 1] + end_col, len(chars))
            for index in range(start, end):
                if chars[index] != "\n":
                    chars[index] = " "
    return "".join(chars).lower()
