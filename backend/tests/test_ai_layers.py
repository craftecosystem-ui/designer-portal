import re
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.ai_layers import (
    MAX_SOURCE_TEXT_CHARS,
    UNRECORDED,
    AiTier,
    Decision,
    LayerKind,
    LayerRuleViolation,
    LayerSource,
    Operation,
    SourceKind,
    acceptance_plan,
    deletion_plan,
    duplicate_of,
    layer_create_plan,
    layer_payload,
    withdrawal_plan,
)

BACKEND = Path(__file__).resolve().parents[1]
SCHEMA_PRISMA = BACKEND / "prisma" / "schema.prisma"
MIGRATION = BACKEND / "prisma" / "migrations" / "20260811090000_dw_ai_layers" / "migration.sql"

AT = datetime(2026, 8, 11, 9, 30, tzinfo=UTC)


def _create(**overrides):
    kwargs = {
        "workshop_id": "wsp_1",
        "kind": LayerKind.RAW_TRANSCRIPT,
        "tier": AiTier.TIER_3,
        "source": LayerSource.media("med_1"),
        "provider": "deepgram",
        "model_id": "nova-3",
        "text": "The dabu paste is mixed with gum and clay.",
        "created_by_id": "usr_1",
    }
    kwargs.update(overrides)
    return layer_create_plan(**kwargs)


def _row(**overrides):
    fields = {
        "id": "lyr_1",
        "designWorkshopId": "wsp_1",
        "kind": "RAW_TRANSCRIPT",
        "tier": "TIER_3",
        "sourceMediaId": "med_1",
        "sourceLayerId": None,
        "provider": "deepgram",
        "modelId": "nova-3",
        "modelVersion": None,
        "language": "multi",
        "producedAt": None,
        "text": "The dabu paste is mixed with gum and clay.",
        "payload": None,
        "acceptedAt": None,
        "acceptedById": None,
        "createdAt": AT,
        "createdById": "usr_1",
        "deletedAt": None,
        "deletedById": None,
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def test_the_migration_enforces_the_source_pair_in_the_database():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert 'CONSTRAINT "DwAiLayer_source_is_exactly_one"' in sql
    assert 'num_nonnulls("sourceMediaId", "sourceLayerId") = 1' in sql
    assert 'CONSTRAINT "DwAiLayer_has_content"' in sql


def test_no_update_this_module_can_produce_touches_content_or_provenance():
    accepted = acceptance_plan(_row(), actor_id="usr_2", at=AT)
    withdrawn = withdrawal_plan(_row(acceptedAt=AT, acceptedById="usr_2"), actor_id="usr_2")
    deleted = deletion_plan(_row(), actor_id="usr_2", at=AT)

    written: set[str] = set()
    for plan in (accepted.layer, withdrawn.layer, deleted):
        assert plan.operation is Operation.UPDATE
        assert plan.where == {"id": "lyr_1"}
        written |= set(plan.data)

    assert written == {"acceptedAt", "acceptedById", "deletedAt", "deletedById"}


@pytest.mark.parametrize("blank", ["", "   ", None])
def test_a_layer_with_no_named_model_is_refused(blank):
    with pytest.raises(LayerRuleViolation) as refused:
        _create(model_id=blank)
    assert UNRECORDED in str(refused.value)

    with pytest.raises(LayerRuleViolation):
        _create(provider=blank)


def test_a_supplied_source_that_names_a_row_as_well_is_refused():
    with pytest.raises(LayerRuleViolation):
        LayerSource(kind=SourceKind.SUPPLIED_TEXT, id="lyr_1", text="a note")
    with pytest.raises(LayerRuleViolation):
        LayerSource(kind=SourceKind.LAYER, id="lyr_1", text="a note")


def test_a_note_longer_than_the_bound_is_refused_and_never_clipped():
    with pytest.raises(LayerRuleViolation) as refused:
        _create(
            kind=LayerKind.PROOFREAD,
            source=LayerSource.supplied_text("x" * (MAX_SOURCE_TEXT_CHARS + 1)),
            text="X.",
        )
    assert str(MAX_SOURCE_TEXT_CHARS) in str(refused.value).replace(",", "")


def test_accepting_records_who_and_when_and_appends_to_the_log():
    plans = acceptance_plan(_row(), actor_id="usr_2", at=AT, note="Read against the recording.")
    assert plans.layer.data == {"acceptedAt": AT, "acceptedById": "usr_2"}
    assert plans.decision.table == "DwAiLayerDecision"
    assert plans.decision.operation is Operation.CREATE
    assert plans.decision.data == {
        "layerId": "lyr_1",
        "decision": Decision.ACCEPTED.value,
        "note": "Read against the recording.",
        "actorId": "usr_2",
    }
    assert list(plans) == [plans.layer, plans.decision]


def test_an_unsigned_acceptance_is_not_an_acceptance():
    with pytest.raises(LayerRuleViolation):
        acceptance_plan(_row(), actor_id="", at=AT)


def test_a_second_acceptance_cannot_overwrite_the_first_person_s_name():
    with pytest.raises(LayerRuleViolation) as refused:
        acceptance_plan(_row(acceptedAt=AT, acceptedById="usr_2"), actor_id="usr_3", at=AT)
    assert "withdraw" in str(refused.value).lower()


def test_withdrawing_clears_the_state_and_keeps_the_history():
    plans = withdrawal_plan(
        _row(acceptedAt=AT, acceptedById="usr_2"), actor_id="usr_3", note="Invented a village name."
    )
    assert plans.layer.data == {"acceptedAt": None, "acceptedById": None}
    assert plans.decision.data["decision"] == Decision.WITHDRAWN.value
    assert plans.decision.data["actorId"] == "usr_3"
    assert plans.decision.data["note"] == "Invented a village name."


def test_a_deleted_layer_can_be_neither_accepted_nor_withdrawn():
    deleted = _row(deletedAt=AT, acceptedAt=AT, acceptedById="usr_2")
    with pytest.raises(LayerRuleViolation):
        acceptance_plan(_row(deletedAt=AT), actor_id="usr_2", at=AT)
    with pytest.raises(LayerRuleViolation):
        withdrawal_plan(deleted, actor_id="usr_2")


def test_a_withheld_layer_keeps_its_provenance_and_loses_every_form_of_its_content():
    withheld = layer_payload(
        _row(text="The dabu paste is mixed with gum and clay.", payload=[{"speaker": 1}]),
        include_text=True,
        text_withheld=True,
    )
    assert withheld["textWithheld"] is True
    assert "text" not in withheld
    assert withheld["preview"] is None
    assert withheld["payload"] is None
    assert withheld["textChars"] is None

    assert withheld["tier"] == "TIER_3"
    assert withheld["modelId"] == "nova-3"
    assert withheld["source"] == {"kind": SourceKind.MEDIA.value, "id": "med_1", "text": None}


def test_a_withheld_layer_loses_the_words_a_verb_was_given_as_well_as_the_ones_it_produced():
    withheld = layer_payload(
        _row(
            kind="PROOFREAD",
            sourceMediaId=None,
            sourceText="the dabu paist is mixt with gum",
            text="The dabu paste is mixed with gum.",
        ),
        text_withheld=True,
    )
    assert withheld["source"] == {"kind": "SUPPLIED_TEXT", "id": None, "text": None}
    assert withheld["preview"] is None


def test_the_list_route_withholds_the_text_of_a_recording_this_caller_may_not_read(monkeypatch):
    import asyncio

    from app.api.routes import design_workshops as routes

    mine = _row(id="lyr_1", sourceMediaId="med_mine", text="My recording, transcribed.")
    theirs = _row(id="lyr_2", sourceMediaId="med_theirs", text="Their recording, transcribed.")
    derived = _row(
        id="lyr_3",
        kind="CLEANED_TRANSCRIPT",
        sourceMediaId=None,
        sourceLayerId="lyr_2",
        text="Their recording, tidied up.",
    )

    async def _workshop(workshop_id, user, **kwargs):
        return SimpleNamespace(id=workshop_id)

    async def _layers(workshop_id, *, include_deleted=False):
        assert include_deleted is True, "the chain walk needs the deleted rungs too"
        return [mine, theirs, derived]

    class _MediaTable:
        async def find_many(self, where):
            clause = where["AND"][0] if "AND" in where else where
            return [
                SimpleNamespace(id=i) for i in clause["id"]["in"] if i == "med_mine"
            ]

    monkeypatch.setattr(routes, "load_workshop_or_404", _workshop)
    monkeypatch.setattr(routes.ai_layers, "workshop_layers", _layers)
    monkeypatch.setattr(routes, "db", SimpleNamespace(mediafile=_MediaTable()))

    from app.services import records as records_service

    async def _no_workshop_arm(_user_id: str) -> list:
        return []

    monkeypatch.setattr(records_service, "_design_workshop_media_branches", _no_workshop_arm)

    async def _no_scoped_grants(_user_id: str) -> tuple[set, dict]:
        return set(), {}

    monkeypatch.setattr(records_service, "granted_scopes", _no_scoped_grants)

    payload = asyncio.run(
        routes.list_ai_layers(
            "wsp_1",
            kind=None,
            includeText=True,
            includeDeleted=False,
            current_user=_person("DESIGNER"),
        )
    )
    items = {item["id"]: item for item in payload["items"]}
    assert items["lyr_1"]["textWithheld"] is False
    assert items["lyr_1"]["text"] == "My recording, transcribed."

    for hidden in ("lyr_2", "lyr_3"):
        assert items[hidden]["textWithheld"] is True, hidden
        assert "text" not in items[hidden]
        assert items[hidden]["preview"] is None
        assert items[hidden]["textChars"] is None
        assert items[hidden]["tier"] == "TIER_3"
        assert items[hidden]["modelId"] == "nova-3"


def test_deletion_is_soft_so_a_declined_suggestion_stays_on_record():
    plan = deletion_plan(_row(), actor_id="usr_2", at=AT)
    assert plan.data["deletedAt"] == AT
    assert plan.operation is Operation.UPDATE


def test_deleting_a_layer_that_others_were_derived_from_is_refused_with_the_count():
    derived = [
        _row(id="lyr_2", kind="CLEANED_TRANSCRIPT", sourceMediaId=None, sourceLayerId="lyr_1")
    ]
    with pytest.raises(LayerRuleViolation) as refused:
        deletion_plan(_row(), actor_id="usr_2", at=AT, derived=derived)
    assert "1 layer" in str(refused.value)
    assert "CLEANED_TRANSCRIPT" in str(refused.value)


def test_the_same_registration_twice_is_a_duplicate():
    existing = [_row()]
    found = duplicate_of(
        existing,
        source=LayerSource.media("med_1"),
        kind=LayerKind.RAW_TRANSCRIPT,
        tier=AiTier.TIER_3,
        provider="deepgram",
        model_id="nova-3",
    )
    assert found is existing[0]


class _DatabaseTouched(Exception):
    pass


class _Tripwire:
    def __getattr__(self, name: str):
        raise _DatabaseTouched(name)


_CALLER: dict[str, object] = {"user": None}


def _person(role: str):
    return SimpleNamespace(id="usr_1", email="x@example.test", name="Test", role=role)


@pytest.fixture
def api(monkeypatch):
    import sys

    import httpx
    from fastapi import FastAPI

    import app.core.db as core_db
    from app.api.routes import design_workshops as routes
    from app.core import deps

    tripwire = _Tripwire()
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", tripwire)
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("app.") and getattr(module, "db", None) is real_db:
            monkeypatch.setattr(module, "db", tripwire)

    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.dependency_overrides[deps.get_current_user] = lambda: _CALLER["user"]

    def call(role: str, method: str, path: str, body=None):
        import asyncio

        _CALLER["user"] = _person(role)

        async def run():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://layers.test") as c:
                response = await c.request(method, f"/api{path}", json=body)
            payload = response.json() if response.content else {}
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            return SimpleNamespace(reached=False, status_code=response.status_code, detail=str(detail))

        try:
            return asyncio.run(run())
        except _DatabaseTouched:
            return SimpleNamespace(reached=True, status_code=None, detail="")

    yield call
    _CALLER["user"] = None


LAYER_WRITES = [
    ("POST", "/design-workshops/wsp_1/ai-layers", {"sourceMediaId": "med_1"}),
    ("POST", "/design-workshops/wsp_1/ai-layers/lyr_1/accept", None),
    ("POST", "/design-workshops/wsp_1/ai-layers/lyr_1/unaccept", None),
    ("DELETE", "/design-workshops/wsp_1/ai-layers/lyr_1", None),
]


@pytest.mark.parametrize(("method", "path", "body"), LAYER_WRITES)
@pytest.mark.parametrize("role", ["RESEARCHER", "PROFESSOR"])
def test_only_the_designer_set_may_write_a_layer(api, role, method, path, body):
    outcome = api(role, method, path, body)
    assert outcome.reached is False
    assert outcome.status_code == 403


@pytest.mark.parametrize("role", ["RESEARCHER", "DESIGNER"])
def test_the_layer_list_is_gated_by_the_workshop_and_not_by_the_role(api, role):
    assert api(role, "GET", "/design-workshops/wsp_1/ai-layers", None).reached is True


def test_the_python_vocabulary_and_the_database_enums_agree():
    schema = SCHEMA_PRISMA.read_text(encoding="utf-8")
    for enum_name, members in (
        ("DwAiLayerKind", {k.value for k in LayerKind}),
        ("DwAiTier", {t.value for t in AiTier}),
        ("DwAiDecision", {d.value for d in Decision}),
    ):
        match = re.search(rf"^enum {enum_name} \{{(.*?)^\}}", schema, re.DOTALL | re.MULTILINE)
        assert match, f"enum {enum_name} is not in schema.prisma"
        declared = {line.strip() for line in match.group(1).splitlines() if line.strip()
                    and not line.strip().startswith("//")}
        assert declared == members, f"{enum_name} has drifted from its Python mirror"
