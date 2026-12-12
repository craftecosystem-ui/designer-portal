from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

DESIGNER = SimpleNamespace(id="u_designer", role="DESIGNER", name="Nandini")


def _client(monkeypatch: pytest.MonkeyPatch, user: Any = DESIGNER) -> TestClient:
    from app.api.routes import questionnaire_v2
    from app.core.deps import get_current_user
    from app.services import questionnaire_transcription

    async def paused(_client: Any = None) -> bool:
        return True

    monkeypatch.setattr(questionnaire_transcription, "is_paused", paused)
    app = FastAPI()
    app.include_router(questionnaire_v2.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_v2_is_dark_when_switched_off_and_the_config_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings, get_settings

    assert Settings.model_fields["questionnaire_v2"].default is True, "the switch-on commit defaults it on"
    monkeypatch.setattr(get_settings(), "questionnaire_v2", False)
    client = _client(monkeypatch)
    config = client.get("/api/questionnaire/config").json()
    assert config["v2Enabled"] is False
    assert config["portal"] == "designer-portal"
    assert set(config["minVersionCode"]) == {"android", "web"}
    assert config["transcriptionPaused"] is True
    refused = client.post("/api/questionnaire/sessions", json={})
    assert refused.status_code == 404
    assert refused.json()["detail"]["code"] == "NOT_FOUND"


class GateDB:
    def __init__(self, *, artisan_state: str | None = None, workshop_state: str | None = None,
                 recording_state: str | None = None) -> None:
        self.artisan_state, self.workshop_state, self.recording_state = artisan_state, workshop_state, recording_state

    def _row(self, subject: str, state: str | None) -> list[dict[str, Any]]:
        if state is None:
            return []
        return [{"subjectId": subject, "state": state, "recordedAt": datetime(2026, 10, 20, tzinfo=UTC), "source": "researcher"}]

    async def query_raw(self, sql: str, *args: Any) -> list[dict[str, Any]]:
        if "consent_current_v" in sql:
            kind = args[0]
            if kind == "RECORDING":
                return self._row("m1", self.recording_state)
            if kind == "ARTISAN":
                return self._row("a1", self.artisan_state) if "a1" in args[2] else []
            if kind == "WORKSHOP":
                return self._row("dw1", self.workshop_state) if "dw1" in args[2] else []
            return []
        if 'FROM "QuestionnaireRecording" r' in sql:
            return [{"m": "m1", "artisanId": "a1"}]
        if 'JOIN "QuestionnaireInterview" i' in sql:
            return [{"m": "m1", "w": "dw1"}]
        return []

    @property
    def designworkshop(self) -> Any:
        async def find_unique(where: dict[str, Any]) -> Any:
            return SimpleNamespace(id=where["id"], dictationConsent="NOT_RECORDED", dictationConsentAt=None, dictationConsentById=None)

        return SimpleNamespace(find_unique=find_unique)


@pytest.mark.parametrize("artisan,workshop,recording,expected", [
    (None, None, None, "ALLOW"),
    ("GRANTED", None, None, "ALLOW"),
    ("REFUSED", None, None, "REFUSED"),
    ("GRANTED", "REFUSED", None, "REFUSED"),
    (None, "GRANTED", "REFUSED", "REFUSED"),
])
def test_the_gate_reads_the_subjects_and_the_design_workshop(artisan, workshop, recording, expected) -> None:
    from app.services import questionnaire_consent

    db = GateDB(artisan_state=artisan, workshop_state=workshop, recording_state=recording)
    details = asyncio.run(questionnaire_consent.verdict_details(["m1"], client=db))
    assert details["m1"]["verdict"] == expected
    assert asyncio.run(questionnaire_consent.verdict("m1", client=db)) == expected


class Tripwire:
    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"a reader touched the database while QUESTIONNAIRE_V2 is off ({name})")


def test_the_readers_read_nothing_while_v2_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings
    from app.services import questionnaire_readers as r

    monkeypatch.setattr(get_settings(), "questionnaire_v2", False)

    trip = Tripwire()
    assert asyncio.run(r.forms_for_design_workshop("dw1", client=trip)) == []
    assert asyncio.run(r.session_counts(["f1"], client=trip)) == {}
    assert asyncio.run(r.answer_counts(["s1"], client=trip)) == {}
    assert asyncio.run(r.covered_pairs("u1", ["sec1"], client=trip)) == set()
    assert asyncio.run(r.session_answers(["s1"], client=trip)) == {}
    assert asyncio.run(r.annexure_sittings(["f1"], design_workshop_id="dw1", client=trip)) == {}


def test_the_shims_run_nothing_while_v2_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings
    from app.questionnaire import shims_dr

    monkeypatch.setattr(get_settings(), "questionnaire_v2", False)

    assert shims_dr.enabled() is False
    assert asyncio.run(shims_dr.form_is_unified("f1", client=Tripwire())) is False
    payload = SimpleNamespace(designWorkshopId="dw1", artisanIds=["a1"], title="Old title")
    assert asyncio.run(shims_dr.create_global_interview(payload, DESIGNER)) is None
