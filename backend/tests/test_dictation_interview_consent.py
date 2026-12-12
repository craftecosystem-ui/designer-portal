from __future__ import annotations

import pytest
from consent_store_fakes import LedgerDb, workshop

from app.services import dictation_consent

pytestmark = pytest.mark.anyio


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture
def ledger_db(monkeypatch) -> LedgerDb:
    fake = LedgerDb()
    monkeypatch.setattr(dictation_consent, "db", fake)
    fake.workshops["ws-1"] = workshop("ws-1", "GRANTED")
    fake.rows["WORKSHOP"]["ws-1"] = "GRANTED"
    return fake


async def test_an_interviewed_artisan_not_linked_to_the_workshop_refuses_the_dictation(ledger_db):
    ledger_db.participants["i1"] = ["outsider"]
    ledger_db.rows["ARTISAN"]["outsider"] = "REFUSED"
    assert (await dictation_consent.workshop_verdict("ws-1")).may_send, "the old gate missed them"
    verdict = await dictation_consent.dictation_verdict("ws-1", interview_id="i1")
    assert not verdict.may_send
    assert verdict.refusal and "refused" in verdict.refusal


async def test_an_artisan_picked_on_an_unsaved_form_refuses_the_dictation(ledger_db):
    ledger_db.rows["ARTISAN"]["a9"] = "REFUSED"
    assert (await dictation_consent.dictation_verdict("ws-1", artisan_ids=["a1"])).may_send
    assert not (await dictation_consent.dictation_verdict("ws-1", artisan_ids=["a1", "a9"])).may_send


async def test_participants_who_agreed_or_never_answered_are_sent(ledger_db):
    ledger_db.participants["i1"] = ["a1", "a2"]
    ledger_db.rows["ARTISAN"]["a1"] = "GRANTED"
    assert (await dictation_consent.dictation_verdict("ws-1", interview_id="i1")).may_send
