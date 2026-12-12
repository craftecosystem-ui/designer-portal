from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

import app.core.db as core_db
import app.services.design_workshop_inspectors as inspectors
import app.services.design_workshop_viewers as viewers
from app.api.router import api_router
from app.core import deps

WORKSHOP_ID = "cminspectorgate000000000w"
STAGE_KEY = "WORKSHOP_SETUP"

EVERY_OTHER_TIER = (
    "CROWDSOURCE_VOLUNTEER",
    "FIELD_CONTRIBUTOR",
    "RESEARCHER",
    "DESIGNER",
    "PROFESSOR",
    "ASSISTANT_DIRECTOR",
    "REGIONAL_DIRECTOR",
    "MINISTRY_ADMIN",
    "ADMIN",
    "MASTER_ADMIN",
)
INSPECTOR = "INSPECTOR"

SERVING_ADMINS = ("MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN")

CANNOT_HOLD_AN_INSPECTION = tuple(t for t in EVERY_OTHER_TIER if t not in SERVING_ADMINS)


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
        return "reached-the-database" if self.reached else f"HTTP {self.status_code}: {self.detail}"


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

    def call(
        method: str, path: str, *, as_role: str, body: dict[str, Any] | None = None
    ) -> _Outcome:
        _CURRENT["user"] = _user(as_role)

        async def run() -> _Outcome:
            transport = httpx.ASGITransport(app=_APP)
            async with httpx.AsyncClient(transport=transport, base_url="http://gate.test") as c:
                response = await c.request(method, f"/api{path}", json=body)
            payload = response.json() if response.content else {}
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            return _Outcome(reached=False, status_code=response.status_code, detail=detail)

        try:
            return asyncio.run(run())
        except _DatabaseTouched:
            return _Outcome(reached=True)

    yield SimpleNamespace(call=call, tripwire=tripwire)
    _CURRENT["user"] = None


@pytest.mark.parametrize(
    "path", ["/design-workshop-inspections", f"/design-workshop-inspections/{WORKSHOP_ID}"]
)
@pytest.mark.parametrize("role", CANNOT_HOLD_AN_INSPECTION)
def test_every_tier_that_cannot_hold_an_inspection_is_refused_the_surface(api, path, role):
    outcome = api.call("GET", path, as_role=role)
    assert outcome.status_code == 403, outcome
    assert api.tripwire.touched is False, "the refusal must fire before any database read"
    assert "/api/design-workshops" not in outcome.detail, (
        "the refusal is field copy and must not name an API path; see NOT_AN_INSPECTOR_DETAIL"
    )
    assert outcome.detail == (
        "This page is for inspectors. Sign out and back in, or ask an administrator."
    )


@pytest.mark.parametrize(
    ("method", "body"),
    [("GET", None), ("PUT", {"userIds": []})],
)
@pytest.mark.parametrize(
    "role",
    [
        "RESEARCHER",
        INSPECTOR,
        "REGIONAL_DIRECTOR",
    ],
)
def test_only_an_assigner_reads_or_writes_the_inspection_roster(api, role, method, body):
    outcome = api.call(
        method, f"/design-workshop-inspections/{WORKSHOP_ID}/inspectors", as_role=role, body=body
    )
    assert outcome.status_code == 403, outcome
    assert api.tripwire.touched is False, "the refusal must fire before any database read"


WRITE_DOORS: tuple[tuple[str, str, dict[str, Any] | None], ...] = (
    ("PATCH", f"/design-workshops/{WORKSHOP_ID}", {"title": "Renamed by an inspector"}),
    ("PUT", f"/design-workshops/{WORKSHOP_ID}/stages/{STAGE_KEY}", {"entries": []}),
    ("PUT", f"/design-workshops/{WORKSHOP_ID}/custom-sections", {"sections": []}),
    (
        "POST",
        f"/design-workshops/{WORKSHOP_ID}/ai-layers",
        {"sourceMediaId": "cminspectorgate000000000m"},
    ),
    ("POST", f"/design-workshops/{WORKSHOP_ID}/dictation-consent", {"decision": "GRANTED"}),
    ("POST", "/design-workshops", {"title": "A workshop an inspector started"}),
)


@pytest.mark.parametrize(("method", "path", "body"), WRITE_DOORS)
def test_an_inspector_is_refused_every_write_door_before_the_database(api, method, path, body):
    outcome = api.call(method, path, as_role=INSPECTOR, body=body)
    assert outcome.status_code == 403, outcome
    assert api.tripwire.touched is False, (
        "the refusal must be decided from the caller's role alone; a gate that runs after the "
        "loader is a gate somebody can reorder without noticing"
    )


def test_an_inspector_still_writes_no_workshop_content(api):
    from app.schemas import design_workshop_review_loop as loop

    assert {"DesignWorkshop", "DwInspectionFeedback", "ReviewLog"} == loop.WRITABLE_TABLES
    assert "DwStageEntry" not in loop.WRITABLE_TABLES


class _Rows:
    def __init__(self, rows: list[Any] | None = None) -> None:
        self.rows = list(rows or [])

    @staticmethod
    def _matches(row: Any, where: dict[str, Any]) -> bool:
        for key, wanted in where.items():
            if key.endswith("_userId"):
                return _Rows._matches(row, wanted)
            if getattr(row, key, None) != wanted:
                return False
        return True

    async def find_unique(self, where: dict[str, Any], include: Any = None) -> Any:
        return next((row for row in self.rows if self._matches(row, where)), None)

    async def find_first(self, where: dict[str, Any], include: Any = None) -> Any:
        return await self.find_unique(where, include)


class _Client:
    def __init__(self, **tables: _Rows) -> None:
        for name, table in tables.items():
            setattr(self, name, table)


VIEWER_ID = "cminspectorgate000000000v"
INSPECTOR_ID = "cminspectorgate000000000i"
@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch):
    tables = {
        "designworkshopviewer": _Rows(
            [SimpleNamespace(designWorkshopId=WORKSHOP_ID, userId=VIEWER_ID)]
        ),
        "designworkshopinspector": _Rows(
            [SimpleNamespace(designWorkshopId=WORKSHOP_ID, userId=INSPECTOR_ID)]
        ),
    }
    client = _Client(**tables)
    for module in (viewers, inspectors):
        monkeypatch.setattr(module, "db", client)
    return SimpleNamespace(db=client, **tables)


def test_an_inspection_row_does_not_satisfy_has_viewer_grant(world):
    assert world.designworkshopinspector.rows, "the fixture must actually hold an inspection"
    assert asyncio.run(viewers.has_viewer_grant(WORKSHOP_ID, INSPECTOR_ID)) is False
    assert asyncio.run(viewers.has_viewer_grant(WORKSHOP_ID, VIEWER_ID)) is True


def test_a_viewer_row_does_not_satisfy_has_inspection_scope(world):
    assert world.designworkshopviewer.rows, "the fixture must actually hold a viewer"
    assert asyncio.run(inspectors.has_inspection_scope(WORKSHOP_ID, VIEWER_ID)) is False
    assert asyncio.run(inspectors.has_inspection_scope(WORKSHOP_ID, INSPECTOR_ID)) is True


OVERSEER_ID = "cminspectorgate0000000d"


@pytest.fixture
def sixth(world, monkeypatch: pytest.MonkeyPatch):
    from app.services import design_workshop_oversight as oversight

    table = _Rows([SimpleNamespace(designWorkshopId=WORKSHOP_ID, userId=OVERSEER_ID)])
    world.db.designworkshopoversight = table
    monkeypatch.setattr(oversight, "db", world.db)
    return SimpleNamespace(oversight=oversight, table=table)


def test_an_oversight_row_does_not_satisfy_has_inspection_scope(sixth):
    assert sixth.table.rows, "the fixture must actually hold an oversight row"
    assert asyncio.run(inspectors.has_inspection_scope(WORKSHOP_ID, OVERSEER_ID)) is False
    assert asyncio.run(inspectors.has_inspection_scope(WORKSHOP_ID, INSPECTOR_ID)) is True


def test_an_inspection_row_does_not_satisfy_has_oversight_scope(world, sixth):
    assert world.designworkshopinspector.rows, "the fixture must actually hold an inspection"
    assert asyncio.run(sixth.oversight.has_oversight_scope(WORKSHOP_ID, INSPECTOR_ID)) is False
    assert asyncio.run(sixth.oversight.has_oversight_scope(WORKSHOP_ID, OVERSEER_ID)) is True


BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND / "app"

THE_NAMES = (
    "has_inspection_scope",
    "inspectable_by_clause",
    "load_inspectable_workshop_or_404",
    "designworkshopinspector",
)
