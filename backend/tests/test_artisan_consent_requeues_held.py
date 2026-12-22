from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from consent_store_fakes import LedgerDb

from app.services import consent_refusal_effects, dictation_consent, questionnaire_transcription

pytestmark = pytest.mark.anyio

USER = SimpleNamespace(id="u1", role="RESEARCHER")


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


async def test_granting_an_artisans_consent_requeues_their_held_recordings_and_a_refusal_does_not(monkeypatch):
    from app.api.routes import artisans as routes

    ledger = LedgerDb()
    monkeypatch.setattr(dictation_consent, "db", ledger)
    artisan = SimpleNamespace(id="a1", createdById="u1", designWorkshopId=None)
    requeued: list[dict[str, Any]] = []

    async def required(_model, _record_id):
        return artisan

    async def not_a_post_holder(*_a, **_k):
        return None

    async def requeue_held(**kwargs: Any) -> int:
        requeued.append({**kwargs, "after": [row[1:5] for row in ledger.appended]})
        return 1

    monkeypatch.setattr(routes, "require_record", required)
    monkeypatch.setattr(routes, "assert_may_write_a_record_filed_under", not_a_post_holder)
    monkeypatch.setattr(questionnaire_transcription, "requeue_held", requeue_held)

    async def nothing_to_withdraw(_artisan_id: str) -> None:
        return None

    monkeypatch.setattr(consent_refusal_effects, "after_artisan_refused", nothing_to_withdraw)

    await routes.record_artisan_consent("a1", routes.ConsentPost(state="REFUSED"), USER)
    assert requeued == []

    out = await routes.record_artisan_consent("a1", routes.ConsentPost(state="GRANTED"), USER)
    assert out["state"] == "GRANTED"
    assert requeued == [
        {
            "artisan_id": "a1",
            "requested_by_id": "u1",
            "after": [
                ("ARTISAN", "a1", "EXTERNAL_PROCESSING", "REFUSED"),
                ("ARTISAN", "a1", "EXTERNAL_PROCESSING", "GRANTED"),
            ],
        }
    ]
