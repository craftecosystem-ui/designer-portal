from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.schemas import (
    design_workshop_approvals as approvals_plans,
    design_workshop_review_loop as loop,
)
from app.services import design_workshop_review_aids as aids
from app.services.stage_schema import stages

AT = datetime(2026, 10, 17, 9, 0, tzinfo=UTC)


def _stage_key(index: int = 0) -> str:
    return stages()[index].key


def _batch(**overrides):
    base = {
        "workshop_id": "dw_1",
        "round": 2,
        "actor_id": "officer_1",
        "at": AT,
        "notes": [
            ("Cost sheet total is wrong.", _stage_key(0), "totalCost"),
            ("Add the second photograph.", _stage_key(1), None),
        ],
    }
    base.update(overrides)
    return loop.note_batch(**base)


def test_a_batch_is_refused_whole():
    with pytest.raises(loop.InspectionRuleViolation):
        _batch(notes=[])
    with pytest.raises(loop.InspectionRuleViolation):
        _batch(notes=[("fine", None, None), ("   ", None, None)])
    with pytest.raises(loop.InspectionRuleViolation):
        _batch(notes=[("fine", "NOT_A_STAGE", None)])
    with pytest.raises(loop.InspectionRuleViolation):
        _batch(notes=[("x", None, None)] * (loop.MAX_BATCH_NOTES + 1))


def test_a_revise_with_neither_sentence_nor_notes_is_still_refused():
    with pytest.raises(loop.InspectionRuleViolation):
        approvals_plans.revise_plans(
            workshop_id="dw_1",
            round=1,
            actor_id="m",
            at=AT,
            note="  ",
            current_status="PRE_SUBMISSION",
            notes=[],
        )


def test_a_snapshot_carries_no_provenance():
    entry = SimpleNamespace(
        id="e1",
        stageKey=_stage_key(0),
        entityKey=stages()[0].entities[0].key,
        ordinal=0,
        clientKey=None,
        data={"title": "A"},
        fieldProvenance=None,
        createdAt=AT,
        updatedAt=AT,
        createdById=None,
    )
    snapshot = aids._snapshot_stages([entry])
    assert "provenance" not in snapshot[_stage_key(0)]
