import asyncio
import sys
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

import app.core.db as core_db
from app.api.router import api_router
from app.core import deps
from app.services.workshop_analytics import (
    analyse_cost_ratios,
    read_observation,
    summarise_adoption,
)


def follow_up(status: str, interval: str = "M12", **extra: Any) -> dict[str, Any]:
    return {"adoptionStatus": status, "interval": interval, **extra}


def observations(*rows: dict[str, Any], workshop_id: str = "w1") -> list[Any]:
    parsed = [read_observation(workshop_id, row) for row in rows]
    return [o for o in parsed if o is not None]


def test_a_withheld_rate_is_None_and_never_zero():
    group = summarise_adoption("CRAFT", "Ikat", observations(follow_up("ADOPTED_IN_PRODUCTION")))
    assert group.rate is None
    assert group.reported is False
    assert group.adopted == 1


ENDPOINT = "/api/analytics/design-workshops"


class _DatabaseTouched(Exception):
    pass


class _Tripwire:
    def __getattr__(self, name: str) -> Any:
        raise _DatabaseTouched(name)


_APP = FastAPI()
_APP.include_router(api_router)
_CURRENT: dict[str, Any] = {"user": None}
_APP.dependency_overrides[deps.get_current_user] = lambda: _CURRENT["user"]


def _call_as(role: str) -> tuple[bool, int | None, str]:
    _CURRENT["user"] = SimpleNamespace(id="u1", email="u1@example.test", name="T", role=role)

    async def run() -> tuple[bool, int | None, str]:
        transport = httpx.ASGITransport(app=_APP)
        async with httpx.AsyncClient(transport=transport, base_url="http://gate.test") as client:
            response = await client.get(ENDPOINT)
        body = response.json() if response.content else {}
        detail = body.get("detail", "") if isinstance(body, dict) else ""
        return False, response.status_code, str(detail)

    try:
        return asyncio.run(run())
    except _DatabaseTouched:
        return True, None, ""


@pytest.fixture(autouse=True)
def _tripwire_db(monkeypatch: pytest.MonkeyPatch):
    tripwire = _Tripwire()
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", tripwire)
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("app.") and getattr(module, "db", None) is real_db:
            monkeypatch.setattr(module, "db", tripwire, raising=False)
    yield


class _FakeDelegate:
    def __init__(self, rows: list[Any], count: int = 0) -> None:
        self._rows = rows
        self._count = count
        self.calls: list[dict[str, Any]] = []

    async def count(self, **kwargs: Any) -> int:
        self.calls.append(kwargs)
        return self._count

    async def find_many(self, **kwargs: Any) -> list[Any]:
        self.calls.append(kwargs)
        where = kwargs.get("where") or {}
        rows = self._rows
        if "deletedAt" in where:
            rows = [r for r in rows if getattr(r, "deletedAt", None) is where["deletedAt"]]
        wanted = (where.get("id") or {}).get("in") if isinstance(where.get("id"), dict) else None
        if wanted is not None:
            rows = [r for r in rows if r.id in wanted]
        if "entityKey" in where:
            rows = [r for r in rows if r.entityKey in where["entityKey"]["in"]]
        return list(rows)


class _FakeDb:
    def __init__(self, workshops: _FakeDelegate, entries: _FakeDelegate) -> None:
        self.designworkshop = workshops
        self.dwstageentry = entries


def _entry(entry_id: str, workshop_id: str, entity_key: str, data: dict[str, Any]) -> Any:
    return SimpleNamespace(id=entry_id, designWorkshopId=workshop_id, entityKey=entity_key,
                           data=data, deletedAt=None)


def _header(workshop_id: str, *, deleted: bool) -> Any:
    return SimpleNamespace(id=workshop_id, title="W", craftName="Ikat", clusterName="Bargarh",
                           state="Odisha", deletedAt=object() if deleted else None)


def test_a_deleted_workshops_rows_never_reach_the_comparison(monkeypatch: pytest.MonkeyPatch):
    from app.api.routes import analytics as module

    entries = _FakeDelegate([
        _entry("e1", "live", "costSheet",
               {"materialCost": "100.00", "labourCost": "0.00", "expectedPrice": "200.00"}),
        _entry("e2", "gone", "costSheet",
               {"materialCost": "100.00", "labourCost": "0.00", "expectedPrice": "900.00"}),
        _entry("e3", "gone", "followUp", {"adoptionStatus": "ADOPTED_IN_PRODUCTION",
                                          "interval": "M12"}),
    ])
    workshops = _FakeDelegate([_header("live", deleted=False), _header("gone", deleted=True)],
                              count=1)
    monkeypatch.setattr(module, "db", _FakeDb(workshops, entries))

    loaded, archive_size, truncated = asyncio.run(module._load())

    assert [w.workshop_id for w in loaded] == ["live"]
    assert archive_size == 1
    assert truncated is False
    groups, _ = analyse_cost_ratios(loaded)
    assert sum(g.sheets for g in groups) == 1
    assert workshops.calls[0] == {"where": {"deletedAt": None}}


@pytest.mark.parametrize("role", ["DESIGNER", "RESEARCHER", "PROFESSOR", "FIELD_CONTRIBUTOR",
                                  "CROWDSOURCE_VOLUNTEER", "INSPECTOR", "ASSISTANT_DIRECTOR"])
def test_everyone_below_admin_is_refused_by_the_ROUTE_and_not_only_by_the_menu(role):
    reached, status_code, detail = _call_as(role)
    assert reached is False, f"{role} reached the handler body"
    assert status_code == 403, f"{role} got {status_code}: {detail}"
    from app.api.routes.analytics import ANALYTICS_REFUSAL

    assert detail == ANALYTICS_REFUSAL


def test_a_regional_director_reads_only_their_posted_workshops(monkeypatch: pytest.MonkeyPatch):
    from app.api.routes import analytics as module
    from app.services.ministry_dashboard import scope_clause

    director = SimpleNamespace(id="rd1", role="REGIONAL_DIRECTOR")
    assert module.analytics_scope(director) == scope_clause(director)
    assert module.analytics_scope(SimpleNamespace(id="ma", role="MINISTRY_ADMIN")) is None

    entries = _FakeDelegate([])
    workshops = _FakeDelegate([], count=0)
    monkeypatch.setattr(module, "db", _FakeDb(workshops, entries))
    asyncio.run(module._load(scope_clause(director)))
    assert workshops.calls[0]["where"]["AND"][1] == scope_clause(director)
    assert entries.calls[0]["where"]["designWorkshop"] == {"is": scope_clause(director)}
