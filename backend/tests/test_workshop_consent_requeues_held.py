from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.services import consent_refusal_effects, dictation_consent, questionnaire_transcription

pytestmark = pytest.mark.anyio

USER = SimpleNamespace(id="u1", role="DESIGNER")


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


async def test_granting_a_workshops_consent_requeues_its_held_recordings_and_a_refusal_does_not(monkeypatch):
    from app.api.routes import design_workshops as routes

    requeued: list[dict[str, Any]] = []
    cancelled: list[str] = []

    async def workshop(*_a, **_k):
        return SimpleNamespace(id="w1")

    async def applied(_plans):
        return SimpleNamespace(id="w1", dictationConsentById="u1")

    async def cancel(workshop_id):
        cancelled.append(workshop_id)
        return 0

    async def nobody(*_a, **_k):
        return None

    async def no_decisions(_workshop_id):
        return []

    async def requeue_held(**kwargs: Any) -> int:
        requeued.append(kwargs)
        return 1

    async def requeue_refused(workshop_id: str, requested_by_id: str) -> int:
        requeued.append({"refused_in": workshop_id, "requested_by_id": requested_by_id})
        return 1

    monkeypatch.setattr(routes, "load_workshop_or_404", workshop)
    monkeypatch.setattr(routes, "workshop_summary", lambda _row: {"id": "w1"})
    monkeypatch.setattr(dictation_consent, "apply_decision", applied)
    monkeypatch.setattr(dictation_consent, "cancel_pending_transcriptions", cancel)
    monkeypatch.setattr(dictation_consent, "actor_name", nobody)
    monkeypatch.setattr(dictation_consent, "workshop_decisions", no_decisions)
    monkeypatch.setattr(questionnaire_transcription, "requeue_held", requeue_held)
    monkeypatch.setattr(routes, "requeue_consent_refused", requeue_refused)
    monkeypatch.setattr(consent_refusal_effects, "after_scope_refused", nobody)

    await routes.record_dictation_consent("w1", routes.DictationConsentIn(decision="REFUSED"), USER)
    assert requeued == [] and cancelled == ["w1"]

    await routes.record_dictation_consent("w1", routes.DictationConsentIn(decision="GRANTED"), USER)
    assert requeued == [
        {"design_workshop_id": "w1", "requested_by_id": "u1"},
        {"refused_in": "w1", "requested_by_id": "u1"},
    ]
