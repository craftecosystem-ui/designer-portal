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
from app.services.feedback_vocabulary import FEEDBACK_KINDS


def _user(role: str = "RESEARCHER", ident: str = "u1") -> SimpleNamespace:
    return SimpleNamespace(
        id=ident,
        email=f"{ident}@example.test",
        name=f"User {ident}",
        role=role,
        canReview=False,
        canDownloadDataset=False,
        canViewProvenance=False,
    )


def _row(**overrides: Any) -> SimpleNamespace:
    base: dict[str, Any] = {
        "id": "r1",
        "userId": "u1",
        "kind": "GRIEVANCE",
        "severity": "HIGH",
        "area": "MEDIA",
        "subject": "Uploads stop at 90%",
        "details": "Every photograph over 4 MB stalls.",
        "client": "WEB",
        "clientVersion": "web",
        "platform": "Chromium",
        "pagePath": "/artisans/new",
        "status": "SUBMITTED",
        "acknowledgedById": None,
        "acknowledgedAt": None,
        "resolvedById": None,
        "resolvedAt": None,
        "responseNote": None,
        "createdAt": "2026-08-30T09:00:00",
        "updatedAt": "2026-08-30T09:00:00",
        "user": SimpleNamespace(id="u1", name="User u1", email="u1@example.test", role="RESEARCHER"),
        "acknowledgedBy": None,
        "resolvedBy": None,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class _Reports:
    def __init__(self, rows: list[Any] | None = None) -> None:
        self.rows = rows if rows is not None else []
        self.created: list[dict[str, Any]] = []
        self.updated: list[tuple[dict[str, Any], dict[str, Any]]] = []
        self.wheres: list[Any] = []
        self.counts: list[Any] = []

    async def create(self, data: dict[str, Any], include: dict | None = None, **_: Any) -> Any:
        self.created.append(data)
        return _row(**{k: v for k, v in data.items() if k != "user"})

    async def find_many(
        self,
        where: Any = None,
        order: Any = None,
        include: dict | None = None,
        skip: int | None = None,
        take: int | None = None,
        **_: Any,
    ) -> list[Any]:
        self.wheres.append(where)
        start = skip or 0
        return self.rows[start:] if take is None else self.rows[start : start + take]

    async def count(self, where: Any = None, **_: Any) -> int:
        self.counts.append(where)
        return len(self.rows)

    async def find_unique(self, where: dict[str, Any], **_: Any) -> Any:
        return next((r for r in self.rows if r.id == where.get("id")), None)

    async def update(self, where: dict[str, Any], data: dict[str, Any], include: dict | None = None, **_: Any) -> Any:
        self.updated.append((where, data))
        current = await self.find_unique(where)
        if current is None:
            return None
        merged = dict(vars(current))
        for key, value in data.items():
            if isinstance(value, dict) and "connect" in value:
                merged[f"{key}Id"] = value["connect"]["id"]
                merged[key] = SimpleNamespace(id=value["connect"]["id"], name="Admin", email="a@x.test", role="ADMIN")
            else:
                merged[key] = value
        return SimpleNamespace(**merged)


_CURRENT: dict[str, Any] = {"user": None}


def _build_app() -> FastAPI:
    application = FastAPI()
    application.include_router(api_router)
    application.dependency_overrides[deps.get_current_user] = lambda: _CURRENT["user"]
    return application


_APP = _build_app()


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch):
    delegate = _Reports()
    fake_db = SimpleNamespace(feedbackreport=delegate, feedback=SimpleNamespace(), user=SimpleNamespace())
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", fake_db)
    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("app.") and getattr(module, "db", None) is real_db:
            monkeypatch.setattr(module, "db", fake_db)
    _CURRENT["user"] = _user()
    yield delegate
    _CURRENT["user"] = None


def _call(method: str, path: str, **kwargs: Any) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=_APP)
        async with httpx.AsyncClient(transport=transport, base_url="http://feedback.test") as client:
            return await client.request(method, f"/api{path}", **kwargs)

    return asyncio.run(run())


def test_filing_a_report_CREATES_and_never_upserts(table: _Reports) -> None:
    response = _call(
        "POST",
        "/feedback/reports",
        json={
            "kind": "GRIEVANCE",
            "severity": "HIGH",
            "area": "MEDIA",
            "subject": "Uploads stop at 90%",
            "details": "Every photograph over 4 MB stalls.",
            "client": "WEB",
            "clientVersion": "web",
            "platform": "Chromium",
            "pagePath": "/artisans/new",
        },
    )

    assert response.status_code == 201, response.text
    assert len(table.created) == 1
    written = table.created[0]
    assert written["user"] == {"connect": {"id": "u1"}}
    assert written["kind"] == "GRIEVANCE"
    assert written["pagePath"] == "/artisans/new"
    assert "status" not in written


def test_an_unknown_kind_is_refused_and_the_refusal_NAMES_the_members(table: _Reports) -> None:
    response = _call("POST", "/feedback/reports", json={"kind": "COMPLAINT", "subject": "s", "details": "d"})

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "COMPLAINT" in detail
    for member in FEEDBACK_KINDS:
        assert member in detail
    assert not table.created


def test_a_kind_is_required(table: _Reports) -> None:
    assert _call("POST", "/feedback/reports", json={"kind": "", "subject": "s", "details": "d"}).status_code == 422


def test_the_inbox_is_admin_and_not_master_admin(table: _Reports) -> None:
    _CURRENT["user"] = _user(role="ADMIN", ident="a1")
    assert _call("GET", "/feedback/reports").status_code == 200

    _CURRENT["user"] = _user(role="PROFESSOR", ident="p1")
    assert _call("GET", "/feedback/reports").status_code == 403


def test_a_reporter_reads_only_their_own_and_the_scope_is_not_a_parameter(table: _Reports) -> None:
    table.rows = [_row()]

    body = _call("GET", "/feedback/reports/mine").json()

    assert body["items"][0]["subject"] == "Uploads stop at 90%"
    assert table.wheres[-1] == {"userId": "u1"}
    assert table.counts[-1] == {"AND": [{"userId": "u1"}, {"NOT": {"status": "RESOLVED"}}]}


def test_a_resolved_report_cannot_be_decided_again(table: _Reports) -> None:
    _CURRENT["user"] = _user(role="ADMIN", ident="a1")
    table.rows = [_row(status="RESOLVED", responseNote="Fixed in this week's build.")]

    response = _call("POST", "/feedback/reports/r1/resolve", json={"note": "Actually, no."})

    assert response.status_code == 409
    assert not table.updated


def test_deciding_a_report_that_no_longer_exists_is_a_404_and_writes_nothing(table: _Reports) -> None:
    _CURRENT["user"] = _user(role="ADMIN", ident="a1")

    assert _call("POST", "/feedback/reports/gone/acknowledge", json={}).status_code == 404
    assert not table.updated


def test_a_reporter_cannot_resolve_their_own_report(table: _Reports) -> None:
    table.rows = [_row()]

    assert _call("POST", "/feedback/reports/r1/resolve", json={"note": "done"}).status_code == 403
    assert not table.updated


def test_a_workshop_selection_cannot_compose_a_predicate_these_tables_have_no_column_for() -> None:
    from app.api.routes.datasets import DATASETS, _build_where

    for name in ("feedback", "feedback-reports"):
        where = _build_where(
            DATASETS[name],
            workshop_ids=["w1", "none"],
            created_by=None,
            updated_since=None,
            created_since=None,
        )
        assert where == {}, f"{name} narrowed by a workshop it has no column for: {where}"
