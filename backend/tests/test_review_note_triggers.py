from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any, Self

import pytest
from fastapi import HTTPException

from app.api.routes import design_workshop_inspections as routes
from app.schemas.design_workshop_inspections import DwInspectionSendBackIn

NOTE = "Stage 7's cost table does not add up."


class _Tx:
    def __init__(self, record: Any) -> None:
        self.designworkshop = SimpleNamespace(find_unique=self._find)
        self.record = record

    async def _find(self, where: dict[str, Any]) -> Any:
        return self.record

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> bool:
        return False


@pytest.fixture
def seams(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    record = SimpleNamespace(
        id="ws_1", title="Kantha, Bolpur", status="PRE_SUBMISSION", submissionRound=1, createdById="d1"
    )
    events: list[str] = []
    calls: list[dict[str, Any]] = []
    still_under_review = {"value": True}

    async def loader(workshop_id: str, user: Any) -> Any:
        return record

    async def apply(client: Any, plan: Any) -> None:
        events.append(f"write:{plan.table}")

    async def apply_guarded(client: Any, plan: Any) -> int:
        events.append("write:guarded")
        return 1 if still_under_review["value"] else 0

    async def answer(row: Any, **kwargs: Any) -> dict[str, Any]:
        return {"id": row.id}

    async def notify(row: Any, **kwargs: Any) -> int:
        events.append("notify")
        calls.append({"record": row, **kwargs})
        return 1

    monkeypatch.setattr(routes, "load_inspectable_workshop_or_404", loader)
    monkeypatch.setattr(routes, "_apply", apply)
    monkeypatch.setattr(routes, "_apply_while_under_review", apply_guarded)
    monkeypatch.setattr(routes, "_feedback_answer", answer)
    monkeypatch.setattr(routes.email_outbox, "notify_review_note", notify)
    monkeypatch.setattr(routes, "db", SimpleNamespace(tx=lambda: _Tx(record)))
    return SimpleNamespace(
        record=record, events=events, calls=calls, still_under_review=still_under_review
    )


INSPECTOR = SimpleNamespace(id="insp_1", name="Ravi Nair", role="INSPECTOR")


def test_a_send_back_the_write_refuses_notifies_nobody(seams: Any) -> None:
    seams.still_under_review["value"] = False
    with pytest.raises(HTTPException):
        asyncio.run(
            routes.send_workshop_back_for_revision(
                "ws_1", DwInspectionSendBackIn(note=NOTE, stageKey=None), INSPECTOR
            )
        )
    assert seams.calls == []
