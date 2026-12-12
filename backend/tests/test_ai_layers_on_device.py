from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.services.ai_layers import LayerKind
from app.services.ai_verbs import (
    ON_DEVICE_MODEL_IDS,
    VerbError,
    on_device,
)

_AT = datetime(2026, 10, 10, 9, 30, tzinfo=UTC)


def _plan(**overrides):
    args = {
        "workshop_id": "wsp_1",
        "kind": LayerKind.PROOFREAD,
        "text": "The dabu paste is pressed onto the cloth.",
        "source_text": "the dabu paist is presed onto the cloth",
        "model_id": "gemma-4-E2B-it.litertlm",
        "model_version": "litertlm-android 0.18.0",
        "language": "en",
        "produced_at": _AT,
        "created_by_id": "usr_1",
    }
    args.update(overrides)
    return on_device(**args)


def test_the_two_pinned_android_models_are_the_only_ones_accepted():
    assert {"gemma-4-E2B-it.litertlm", "gemma-4-E4B-it.litertlm"} == ON_DEVICE_MODEL_IDS
    with pytest.raises(VerbError):
        _plan(model_id="some-other-model.litertlm")


def test_no_acceptance_is_set_by_a_device_layer():
    data = _plan().data
    assert not any(key.startswith("accepted") for key in data)


class _DatabaseTouched(Exception):
    pass


class _Tripwire:
    def __getattr__(self, name: str):
        raise _DatabaseTouched(name)


_CALLER: dict[str, object] = {"user": None}

_BODY = {
    "kind": "PROOFREAD",
    "text": "The dabu paste is pressed onto the cloth.",
    "provider": "litert-lm",
    "modelId": "gemma-4-E2B-it.litertlm",
    "modelVersion": "litertlm-android 0.18.0",
    "language": "en",
    "producedAt": "2026-10-10T09:30:00+05:30",
    "sourceText": "the dabu paist is presed onto the cloth",
}
_PATH = "/design-workshops/wsp_1/ai-layers/on-device"


@pytest.fixture
def api(monkeypatch):
    import sys

    import httpx
    from fastapi import FastAPI

    import app.core.db as core_db
    from app.api.routes import design_workshops as routes
    from app.core import deps

    tripwire = _Tripwire()
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", tripwire)
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("app.") and getattr(module, "db", None) is real_db:
            monkeypatch.setattr(module, "db", tripwire)

    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.dependency_overrides[deps.get_current_user] = lambda: _CALLER["user"]

    def call(role: str, body):
        import asyncio

        _CALLER["user"] = SimpleNamespace(id="usr_1", email="x@example.test", name="T", role=role)

        async def run():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://tier2.test") as c:
                response = await c.post(f"/api{_PATH}", json=body)
            return SimpleNamespace(reached=False, status_code=response.status_code)

        try:
            return asyncio.run(run())
        except _DatabaseTouched:
            return SimpleNamespace(reached=True, status_code=None)

    yield call
    _CALLER["user"] = None


@pytest.mark.parametrize("role", ["RESEARCHER", "PROFESSOR"])
def test_only_the_designer_set_may_record_a_device_layer(api, role):
    outcome = api(role, _BODY)
    assert outcome.reached is False
    assert outcome.status_code == 403


@pytest.mark.parametrize(
    "change",
    [
        {"tier": "TIER_3"},
        {"producedAt": "yesterday"},
        {"sourceLayerId": "lyr_1"},
    ],
)
def test_a_body_that_is_not_the_device_contract_is_refused_before_any_gate(api, change):
    outcome = api("DESIGNER", {**_BODY, **change})
    assert outcome.reached is False
    assert outcome.status_code == 422
