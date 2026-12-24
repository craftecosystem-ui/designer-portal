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
