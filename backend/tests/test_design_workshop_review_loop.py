import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.schemas import design_workshop_review_loop as loop
from app.schemas.design_workshops import DESIGN_WORKSHOP_STATUSES

BACKEND = Path(__file__).resolve().parents[1]
SCHEMA = BACKEND / "prisma" / "schema.prisma"
MIGRATIONS = BACKEND / "prisma" / "migrations"

STATUSES = (
    "DRAFT",
    "IN_PROGRESS",
    "COMPLETE",
    "PRE_SUBMISSION",
    "NEEDS_REVISION",
    "SUBMITTED",
    "APPROVED",
    "ARCHIVED",
)


def _enum_members(name: str) -> set[str]:
    text = SCHEMA.read_text(encoding="utf-8")
    block = re.search(rf"^enum {name} \{{(.*?)^\}}", text, re.DOTALL | re.MULTILINE)
    assert block, f"enum {name} is not in schema.prisma"
    return {
        line.strip()
        for line in block.group(1).splitlines()
        if line.strip() and not line.strip().startswith(("/", "#", "-"))
    }


def test_the_graph_covers_every_status_the_schema_declares():
    declared = _enum_members("DesignWorkshopStatus")
    assert declared == set(STATUSES)
    assert set(DESIGN_WORKSHOP_STATUSES) == declared
    assert set(loop.LEGAL_TRANSITIONS) == declared
    for token, onward in loop.LEGAL_TRANSITIONS.items():
        assert onward <= declared, f"{token} points at a status the schema does not declare"


def test_approved_has_no_edge_a_header_patch_may_make():
    assert loop.patchable_from(loop.APPROVED) == frozenset(), (
        "APPROVED has acquired an outward edge a header edit may make. If that is ARCHIVED, the "
        "two-hop path APPROVED -> ARCHIVED -> PRE_SUBMISSION is open again and an approval can be "
        "laundered away with no audit entry."
    )


def test_the_four_decision_edges_are_refused_to_a_header_patch():
    assert len(loop.DECISION_EDGES) == 5
    for current, nxt in loop.DECISION_EDGES:
        refusal = loop.transition_refusal(current, nxt)
        assert refusal, f"{current} -> {nxt} is not refused to a header patch"
        assert "/design-workshop" in refusal, (
            f"the refusal for {current} -> {nxt} does not name the route that owns it"
        )
        assert loop.transition_refusal(current, nxt, by_decision_route=True) is None


def test_an_unknown_current_status_fails_closed():
    refusal = loop.transition_refusal("SOMETHING_NEW", loop.APPROVED)
    assert refusal and "isn't recognised" in refusal


def _plan_kwargs(**overrides):
    base = {
        "workshop_id": "dw_1",
        "round": 2,
        "actor_id": "officer_1",
        "at": datetime(2026, 9, 13, 10, 0, tzinfo=UTC),
        "note": "Stage 14's cost sheet does not add up.",
    }
    base.update(overrides)
    return base


def test_an_inspection_decision_cannot_be_written_into_a_stage_entry():
    with pytest.raises(loop.InspectionRuleViolation) as raised:
        loop.InspectionWritePlan(
            table="DwStageEntry", operation=loop.Operation.CREATE, data={"data": {}}
        )
    message = str(raised.value)
    for table in loop.WRITABLE_TABLES:
        assert table in message, "the refusal must name where the decision may be written"


def test_an_update_names_one_row_and_a_create_names_none():
    with pytest.raises(loop.InspectionRuleViolation):
        loop.InspectionWritePlan(
            table="DesignWorkshop", operation=loop.Operation.UPDATE, data={"status": "X"}
        )
    with pytest.raises(loop.InspectionRuleViolation):
        loop.InspectionWritePlan(
            table="ReviewLog",
            operation=loop.Operation.CREATE,
            data={"recordId": "dw_1"},
            where={"id": "dw_1"},
        )


def test_a_round_of_zero_is_refused_by_the_plan():
    with pytest.raises(loop.InspectionRuleViolation) as raised:
        loop.feedback_plan(**_plan_kwargs(round=0))
    message = str(raised.value)
    assert "submissionRound" not in message
    assert "DwInspectionFeedback_round_check" not in message
    assert "couldn't be filed" in message


def test_a_blank_note_is_refused():
    for blank in ("", "   ", "\n\t "):
        with pytest.raises(loop.InspectionRuleViolation) as raised:
            loop.send_back_plans(**_plan_kwargs(note=blank))
        assert str(raised.value) == (
            "Comments are required when sending a record back for revision"
        )


def test_a_note_over_the_cap_is_refused():
    too_long = "x" * (loop.MAX_DESIGN_WORKSHOP_FEEDBACK_CHARS + 1)
    with pytest.raises(loop.InspectionRuleViolation):
        loop.feedback_plan(**_plan_kwargs(note=too_long))
    fits = "x" * loop.MAX_DESIGN_WORKSHOP_FEEDBACK_CHARS
    assert loop.feedback_plan(**_plan_kwargs(note=fits)).data["note"] == fits


def test_a_clock_in_the_future_is_refused_rather_than_corrected():
    at = datetime(2026, 9, 13, 10, 0, tzinfo=UTC)
    with pytest.raises(loop.InspectionRuleViolation) as raised:
        loop.feedback_plan(**_plan_kwargs(at=at, recorded_at=at + timedelta(hours=2)))
    assert "clock set ahead" in str(raised.value)
    inside = at + loop.MAX_DEVICE_CLOCK_SKEW - timedelta(minutes=1)
    assert loop.feedback_plan(**_plan_kwargs(at=at, recorded_at=inside)).data["recordedAt"] == inside


ENUM_MIGRATIONS = (
    MIGRATIONS / "20260913130000_design_workshop_review_statuses" / "migration.sql",
    MIGRATIONS / "20260913130100_review_record_type_design_workshop" / "migration.sql",
)
TABLE_MIGRATION = MIGRATIONS / "20260913130200_dw_inspection_feedback" / "migration.sql"


def _statements(path: Path) -> list[str]:
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines() if not line.strip().startswith("--")
    ]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def test_the_enum_migrations_are_alter_type_only():
    for path in ENUM_MIGRATIONS:
        for statement in _statements(path):
            assert statement.startswith("ALTER TYPE"), f"{path.name} carries {statement[:60]!r}"
            assert "ADD VALUE IF NOT EXISTS" in statement
    table_sql = TABLE_MIGRATION.read_text(encoding="utf-8")
    body = "\n".join(
        line for line in table_sql.splitlines() if not line.strip().startswith("--")
    )
    for token in ("PRE_SUBMISSION", "NEEDS_REVISION", "APPROVED", "DESIGN_WORKSHOP"):
        assert token not in body, (
            f"{token} is USED in the same migration wave that adds it; the deploy fails with "
            f"'unsafe use of new value of enum type'"
        )


def test_the_migration_matches_the_model():
    sql = TABLE_MIGRATION.read_text(encoding="utf-8")
    assert 'CONSTRAINT "DwInspectionFeedback_round_check" CHECK ("round" >= 1)' in sql
    for index in (
        "DwInspectionFeedback_designWorkshopId_createdAt_idx",
        "DwInspectionFeedback_designWorkshopId_round_idx",
        "DwInspectionFeedback_actorId_idx",
        "DesignWorkshop_deletedAt_submissionRound_idx",
        "DesignWorkshop_reviewedById_idx",
    ):
        assert index in sql, f"{index} is in the model and not in the migration"
    assert "ON DELETE SET NULL" in sql
    assert "ON DELETE CASCADE" in sql
    assert "ON DELETE RESTRICT" in sql
    for column in ("reviewNotes", "reviewedById", "reviewedAt", "submissionRound"):
        assert f'ADD COLUMN IF NOT EXISTS "{column}"' in sql


def _row(**overrides):
    base = {
        "id": "fb_1",
        "designWorkshopId": "dw_1",
        "round": 2,
        "stageKey": None,
        "fieldKey": None,
        "note": "Stage 14's cost sheet does not add up.",
        "sentBack": True,
        "actorId": "officer_1",
        "actor": SimpleNamespace(name="R. Mahapatra"),
        "recordedAt": None,
        "createdAt": datetime(2026, 9, 13, 10, 0, tzinfo=UTC),
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_feedback_payload_has_the_eleven_keys_the_clients_decode():
    assert set(loop.feedback_payload(_row())) == {
        "id",
        "designWorkshopId",
        "round",
        "stageKey",
        "fieldKey",
        "note",
        "sentBack",
        "byApprovingAuthority",
        "actorPost",
        "actorId",
        "actorName",
        "recordedAt",
        "createdAt",
    }


def test_can_edit_others_record_is_still_false_for_an_inspector():
    from app.core import deps

    inspector = SimpleNamespace(role="INSPECTOR")
    for creator_role in sorted(deps.ROLE_RANK):
        assert deps.can_edit_others_record(inspector, creator_role) is False, creator_role
