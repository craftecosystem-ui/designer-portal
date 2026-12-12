from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.api.routes import data_access


class _Interviews:
    def __init__(self, rows: dict[str, Any]) -> None:
        self.rows = rows

    async def find_unique(self, where: dict[str, Any], **_: Any) -> Any:
        return self.rows.get(where["id"])


class _Comments:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows

    async def find_many(self, where: dict[str, Any], **_: Any) -> list[Any]:
        return [row for row in self.rows if row.recordId == where["recordId"]]


def test_comments_on_a_deleted_interview_are_as_hidden_as_the_interview(monkeypatch):
    interviews = {
        "i-live": SimpleNamespace(id="i-live", deletedAt=None),
        "i-gone": SimpleNamespace(id="i-gone", deletedAt=datetime(2026, 12, 1, tzinfo=UTC)),
    }
    comments = [SimpleNamespace(id=f"c-{key}", recordId=key) for key in interviews]
    monkeypatch.setattr(
        data_access,
        "db",
        SimpleNamespace(questionnaireinterview=_Interviews(interviews), entrycomment=_Comments(comments)),
    )
    monkeypatch.setattr(data_access, "public_encode", lambda rows: [row.id for row in rows])
    reader = SimpleNamespace(id="u2", role="RESEARCHER")

    def read(record_id: str) -> Any:
        return asyncio.run(data_access.list_comments(recordType="questionnaire", recordId=record_id, _=reader))

    assert read("i-live") == ["c-i-live"]
    with pytest.raises(HTTPException) as refused:
        read("i-gone")
    assert refused.value.status_code == 404
