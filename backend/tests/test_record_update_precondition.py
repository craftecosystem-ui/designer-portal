from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas.records import (
    ProductUpdate,
)
from app.services import records as records_service

STORED_AT = datetime(2026, 9, 3, 10, 0, 0, tzinfo=UTC)


def _record(updated_at: Any = STORED_AT) -> Any:
    return SimpleNamespace(id="rec-1", updatedAt=updated_at)


def test_an_unparseable_precondition_is_refused_rather_than_ignored():
    with pytest.raises(ValidationError, match="expectedUpdatedAt"):
        ProductUpdate(expectedUpdatedAt="last tuesday")


def test_a_stale_precondition_is_a_409_carrying_one_quotable_sentence_and_both_times():
    stale = STORED_AT - timedelta(hours=2)
    with pytest.raises(HTTPException) as caught:
        records_service.assert_expected_updated_at(_record(), stale)
    assert caught.value.status_code == 409
    detail = caught.value.detail
    assert detail["code"] == "record_changed"
    assert detail["message"] == "Someone else changed this record after this edit was composed."
    assert detail["message"].count(".") == 1
    assert detail["expectedUpdatedAt"] == stale.isoformat()
    assert detail["currentUpdatedAt"] == STORED_AT.isoformat()


def test_a_row_with_no_stored_timestamp_passes_rather_than_inventing_a_refusal():
    records_service.assert_expected_updated_at(_record(None), STORED_AT)
    records_service.assert_expected_updated_at(SimpleNamespace(id="rec-1"), STORED_AT)


def test_every_update_route_asks_before_it_writes_the_audit_row():
    from pathlib import Path

    routes = Path(__file__).resolve().parents[1] / "app" / "api" / "routes"
    for module, guard in (
        ("artisans.py", 'guard_record_edit(artisan'),
        ("crafts.py", 'guard_record_edit(craft'),
        ("products.py", 'guard_record_edit(product'),
        ("tools.py", "guard_record_edit("),
        ("processes.py", 'guard_record_edit(process, current_user, data'),
        ("workshops.py", "privileged = access.at_least"),
    ):
        source = (routes / module).read_text(encoding="utf-8")
        assert "take_expected_updated_at(data)" in source, module
        asked = source.index("assert_expected_updated_at(")
        wrote = source.index(guard)
        assert asked < wrote, f"{module}: the precondition must be asked above the ledger write"


def test_every_update_route_takes_the_key_out_of_the_body():
    from pathlib import Path

    routes = Path(__file__).resolve().parents[1] / "app" / "api" / "routes"
    for module in ("artisans.py", "crafts.py", "products.py", "tools.py", "processes.py", "workshops.py"):
        source = (routes / module).read_text(encoding="utf-8")
        popped = source.index("take_expected_updated_at(data)")
        asked = source.index("assert_expected_updated_at(")
        assert popped < asked, f"{module}: pop it out of the body before asking the question"


def test_the_interview_route_pops_the_key_and_asks_before_the_ledger_write():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app" / "api" / "routes" / "questionnaire.py").read_text(
        encoding="utf-8"
    )
    body = source[source.index("async def update_interview(") :]
    popped = body.index("take_expected_updated_at(data)")
    asked = body.index("claim_expected_updated_at(tx.questionnaireinterview, interview")
    wrote = body.index("guard_record_edit(")
    assert popped < asked < wrote
