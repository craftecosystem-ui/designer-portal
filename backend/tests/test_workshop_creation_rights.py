import asyncio
import inspect
import sys
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

import app.core.db as core_db
from app.api.router import api_router
from app.api.routes import design_workshops as design_workshop_routes, workshops as workshop_routes
from app.core import deps

WORKSHOP_CREATE_FLOOR = 48

WORKSHOP_BODY: dict[str, Any] = {
    "title": "Gate test workshop",
    "date": "2026-10-01",
    "place": "Bhuj",
    "location": {
        "latitude": 23.25,
        "longitude": 69.67,
        "state": "Gujarat",
        "district": "Kutch",
    },
}

DESIGN_WORKSHOP_BODY: dict[str, Any] = {"title": "Gate test design workshop"}


class _DatabaseTouched(Exception):
    pass


class _Tripwire:
    def __init__(self) -> None:
        object.__setattr__(self, "touched", False)

    def __getattr__(self, name: str) -> Any:
        object.__setattr__(self, "touched", True)
        raise _DatabaseTouched(name)


class _Outcome:
    def __init__(self, *, reached: bool, status_code: int | None = None, detail: Any = "") -> None:
        self.reached = reached
        self.status_code = status_code
        self.detail = str(detail)

    def __repr__(self) -> str:  # pragma: no cover - only read out of a failure message
        return "admitted (went to write a row)" if self.reached else f"HTTP {self.status_code}: {self.detail}"


_CURRENT: dict[str, Any] = {"user": None}


def _build_app() -> FastAPI:
    application = FastAPI()
    application.include_router(api_router)
    application.dependency_overrides[deps.get_current_user] = lambda: _CURRENT["user"]
    return application


_APP = _build_app()


def _user(role: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=f"u-{role.lower()}", email=f"{role.lower()}@example.test", name="Gate Test", role=role
    )


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch):
    tripwire = _Tripwire()
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", tripwire)
    for module in list(sys.modules.values()):
        name = getattr(module, "__name__", "")
        if name.startswith("app.") and getattr(module, "db", None) is real_db:
            monkeypatch.setattr(module, "db", tripwire)

    def call(method: str, path: str, *, as_role: str, body: dict[str, Any] | None = None) -> _Outcome:
        _CURRENT["user"] = _user(as_role)

        async def run() -> _Outcome:
            transport = httpx.ASGITransport(app=_APP)
            async with httpx.AsyncClient(transport=transport, base_url="http://gate.test") as client:
                response = await client.request(method, f"/api{path}", json=body)
            payload = response.json() if response.content else {}
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            return _Outcome(reached=False, status_code=response.status_code, detail=detail)

        try:
            return asyncio.run(run())
        except _DatabaseTouched:
            return _Outcome(reached=True)

    yield SimpleNamespace(call=call, tripwire=tripwire)
    _CURRENT["user"] = None


def _create_a_workshop(api, role: str) -> _Outcome:
    return api.call("POST", "/workshops", as_role=role, body=WORKSHOP_BODY)


def _create_a_design_workshop(api, role: str) -> _Outcome:
    return api.call("POST", "/design-workshops", as_role=role, body=DESIGN_WORKSHOP_BODY)


def test_a_designer_may_not_open_a_workshop(api):
    outcome = _create_a_workshop(api, "DESIGNER")
    assert outcome.status_code == 403, outcome


@pytest.mark.parametrize(
    "role", sorted(r for r, rank in deps.ROLE_RANK.items() if rank < WORKSHOP_CREATE_FLOOR)
)
def test_every_tier_below_the_ministry_is_refused(api, role: str):
    outcome = _create_a_workshop(api, role)
    assert outcome.status_code == 403, outcome


def test_a_designer_may_not_open_a_design_workshop(api):
    outcome = _create_a_design_workshop(api, "DESIGNER")
    assert outcome.status_code == 403, outcome


def test_the_create_gate_is_wired_to_the_route(api):
    source = inspect.getsource(workshop_routes.create_workshop)
    assert "Depends(require_workshop_opener)" in source, (
        "POST /workshops no longer declares its own create gate on the route signature"
    )
    assert "Depends(require_workshop_manager)" not in source, (
        "the create route is back on the EDIT gate — Professor and above can open workshops again"
    )


def test_the_design_workshop_create_gate_is_wired_to_its_route(api):
    source = inspect.getsource(design_workshop_routes.create_design_workshop)
    assert "assert_can_create_design_workshops(current_user)" in source
