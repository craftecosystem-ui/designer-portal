import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse

import app.core.db as core_db
from app.api.routes import usage as usage_routes
from app.core import deps
from app.main import UsageEventMiddleware
from app.services import usage

WORKSHOP_ID = "ckv9r2m4x0001qz8h3n7d2f5g"

SINCE = datetime(2026, 8, 1, tzinfo=UTC)
UNTIL = datetime(2026, 8, 15, tzinfo=UTC)


class _UsageEventTable:
    def __init__(self) -> None:
        self.batches: list[list[dict[str, Any]]] = []
        self.group_by_calls: list[dict[str, Any]] = []
        self.groups: list[dict[str, Any]] = []
        self.fails = False

    async def create_many(self, data: Any) -> int:
        if self.fails:
            raise RuntimeError("the database is not accepting writes")
        rows = list(data)
        self.batches.append(rows)
        return len(rows)

    async def group_by(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.group_by_calls.append(kwargs)
        by = kwargs.get("by") or []
        return [group for group in self.groups if all(key in group for key in by)]

    @property
    def rows(self) -> list[dict[str, Any]]:
        return [row for batch in self.batches for row in batch]


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch) -> Iterator[_UsageEventTable]:
    delegate = _UsageEventTable()
    fake_db = SimpleNamespace(usageevent=delegate)
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", fake_db)
    for module in list(sys.modules.values()):
        if (
            getattr(module, "__name__", "").startswith("app.")
            and getattr(module, "db", None) is real_db
        ):
            monkeypatch.setattr(module, "db", fake_db)
    usage.reset_buffer()
    usage.register_known_templates(())
    yield delegate
    usage.reset_buffer()
    usage.register_known_templates(())


def _probe_app() -> FastAPI:
    application = FastAPI()

    @application.get("/design-workshops/{workshop_id}")
    async def one(workshop_id: str) -> dict[str, Any]:  # pragma: no cover - exercised over HTTP
        return {"id": workshop_id}

    @application.get("/design-workshops/{workshop_id}/signed-in")
    async def signed_in(
        workshop_id: str,
        current_user: Any = Depends(deps.get_current_user),
    ) -> dict[str, Any]:  # pragma: no cover - exercised over HTTP
        return {"id": deps.get_value(current_user, "id")}

    @application.get("/design-workshops/{workshop_id}/boom")
    async def boom(workshop_id: str) -> dict[str, Any]:  # pragma: no cover - exercised over HTTP
        raise RuntimeError("the handler fell over")

    @application.get("/design-workshops/{workshop_id}/stream")
    async def stream(workshop_id: str) -> StreamingResponse:  # pragma: no cover - over HTTP
        async def chunks() -> Any:
            for index in range(4):
                yield f"chunk-{index};".encode()

        return StreamingResponse(chunks(), media_type="text/plain")

    @application.get("/health")
    async def health() -> dict[str, str]:  # pragma: no cover - exercised over HTTP
        return {"status": "ok"}

    @application.get("/usage/routes")
    async def usage_routes_stub() -> dict[str, Any]:  # pragma: no cover - exercised over HTTP
        return {"items": []}

    application.add_middleware(UsageEventMiddleware)
    return application


def _range(since: datetime, until: datetime) -> dict[str, str]:
    return {"from": since.isoformat(), "to": until.isoformat()}


async def _get(application: FastAPI, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=application, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://usage.test") as client:
        return await client.get(path, **kwargs)


async def _written(table: _UsageEventTable) -> list[dict[str, Any]]:
    await usage.flush()
    return table.rows


async def test_one_request_records_one_event_with_the_template_not_the_path(
    table: _UsageEventTable,
) -> None:
    response = await _get(_probe_app(), f"/design-workshops/{WORKSHOP_ID}")
    rows = await _written(table)

    assert response.status_code == 200
    assert len(rows) == 1
    row = rows[0]
    assert row["routeTemplate"] == "/design-workshops/{workshop_id}"
    assert row["method"] == "GET"
    assert row["statusCode"] == 200
    assert row["clientApp"] == "api"
    assert WORKSHOP_ID not in " ".join(str(value) for value in row.values())
    assert isinstance(row["durationMs"], int)
    assert row["durationMs"] >= 0


async def test_a_404_records_a_placeholder_and_never_the_url_that_was_asked_for(
    table: _UsageEventTable,
) -> None:
    application = _probe_app()

    missing = await _get(application, f"/artisans/{WORKSHOP_ID}")
    redirect = await _get(application, f"/design-workshops/{WORKSHOP_ID}/")
    rows = await _written(table)

    assert missing.status_code == 404
    assert redirect.status_code == 307
    assert [row["routeTemplate"] for row in rows] == [usage.UNMATCHED_ROUTE, usage.UNMATCHED_ROUTE]
    assert [row["statusCode"] for row in rows] == [404, 307]
    assert WORKSHOP_ID not in " ".join(str(value) for row in rows for value in row.values())


async def test_an_unasked_account_counts_as_agreeing_and_its_rows_say_so(
    table: _UsageEventTable, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _user(credentials: Any, *, allowed_scopes: Any) -> Any:
        return SimpleNamespace(id="u-42", role="DESIGNER", usageConsent="NOT_RECORDED")

    monkeypatch.setattr(deps, "_user_from_bearer", _user)

    response = await _get(_probe_app(), f"/design-workshops/{WORKSHOP_ID}/signed-in")
    rows = await _written(table)

    assert response.json() == {"id": "u-42"}, "the identity did reach the handler"
    assert usage.DEFAULT_UNASKED_COLLECTION is usage.UnaskedCollection.ATTRIBUTED
    assert rows[0]["routeTemplate"] == "/design-workshops/{workshop_id}/signed-in"
    assert rows[0]["userId"] == "u-42"
    assert rows[0]["consentState"] == "GRANTED"
    assert rows[0]["consentBasis"] == "UNANSWERED_DEFAULT", (
        "a grant nobody gave must stay distinguishable from one somebody gave"
    )


async def test_a_recorder_that_throws_cannot_reach_the_client(
    table: _UsageEventTable, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def _explode(**kwargs: Any) -> bool:
        raise RuntimeError("the recorder fell over")

    monkeypatch.setattr(usage, "record_event", _explode)

    with caplog.at_level("WARNING"):
        response = await _get(_probe_app(), f"/design-workshops/{WORKSHOP_ID}")

    assert response.status_code == 200
    assert response.json() == {"id": WORKSHOP_ID}
    assert [r for r in caplog.records if "could not record" in r.getMessage()], caplog.text


async def test_a_database_that_refuses_the_write_never_reaches_a_request(
    table: _UsageEventTable, caplog: pytest.LogCaptureFixture
) -> None:
    table.fails = True

    with caplog.at_level("WARNING"):
        response = await _get(_probe_app(), f"/design-workshops/{WORKSHOP_ID}")
        written = await usage.flush()

    assert response.status_code == 200
    assert written == 0
    assert table.batches == []
    assert [r for r in caplog.records if "could not write" in r.getMessage()], caplog.text
    assert usage.buffer_stats()["retryPending"] == 1


_CALLER: dict[str, Any] = {"user": None}


def _read_app() -> FastAPI:
    application = FastAPI()
    application.include_router(usage_routes.router)
    application.dependency_overrides[deps.get_current_user] = lambda: _CALLER["user"]
    return application


@pytest.fixture
def caller() -> Iterator[dict[str, Any]]:
    _CALLER["user"] = None
    yield _CALLER
    _CALLER["user"] = None


async def test_the_aggregates_refuse_a_designer_and_say_where_their_own_data_is(
    table: _UsageEventTable, caller: dict[str, Any]
) -> None:
    caller["user"] = SimpleNamespace(id="d-1", role="DESIGNER")
    application = _read_app()

    routes = await _get(application, "/usage/routes", params=_range(SINCE, UNTIL))
    collection = await _get(application, "/usage/collection")

    assert routes.status_code == 403
    assert collection.status_code == 403
    assert "Yours is in Settings" in routes.json()["detail"]


async def test_the_route_aggregate_pages_and_never_emits_a_user_id(
    table: _UsageEventTable, caller: dict[str, Any]
) -> None:
    caller["user"] = SimpleNamespace(id="a-1", role="ADMIN")
    template = "/design-workshops/{workshop_id}"
    table.groups = [
        {
            "routeTemplate": template,
            "statusCode": 200,
            "_count": {"_all": 40},
            "_avg": {"durationMs": 120.0},
            "_max": {"durationMs": 900},
        },
        {
            "routeTemplate": template,
            "statusCode": 500,
            "_count": {"_all": 2},
            "_avg": {"durationMs": 30.0},
            "_max": {"durationMs": 60},
        },
    ] + [
        {"routeTemplate": template, "userId": f"u-{index}", "_count": {"_all": 6}}
        for index in range(6)
    ]

    response = await _get(
        _read_app(), "/usage/routes", params={**_range(SINCE, UNTIL), "template": template}
    )

    body = response.json()
    assert response.status_code == 200, response.text
    assert {"items", "total", "page", "pageSize", "pages"} <= set(body)
    assert body["items"][0]["routeTemplate"] == template
    assert body["items"][0]["requests"] == 42
    assert body["items"][0]["identifiedUsers"] == 6
    assert body["totalsForThisPage"] == {
        "routes": 1,
        "routesWithheld": 0,
        "requests": 42,
        "ok": 40,
        "clientErrors": 0,
        "serverErrors": 2,
    }
    assert "u-0" not in response.text


async def test_a_screen_too_few_people_used_is_withheld_rather_than_reported_as_a_number(
    table: _UsageEventTable, caller: dict[str, Any]
) -> None:
    caller["user"] = SimpleNamespace(id="a-1", role="ADMIN")
    template = "/design-workshops/{workshop_id}"
    table.groups = [
        {
            "routeTemplate": template,
            "statusCode": 200,
            "_count": {"_all": 9},
            "_avg": {"durationMs": 100.0},
            "_max": {"durationMs": 400},
        },
        {"routeTemplate": template, "userId": "u-1", "_count": {"_all": 5}},
        {"routeTemplate": template, "userId": "u-2", "_count": {"_all": 4}},
    ]

    response = await _get(
        _read_app(), "/usage/routes", params={**_range(SINCE, UNTIL), "template": template}
    )

    entry = response.json()["items"][0]
    assert entry["withheld"] is True
    assert entry["requests"] is None
    assert entry["identifiedUsers"] is None
    assert str(usage.MIN_IDENTIFIED_USERS_FOR_ROUTE) in entry["withheldBecause"]
    assert response.json()["totalsForThisPage"] == {
        "routes": 0,
        "routesWithheld": 1,
        "requests": 0,
        "ok": 0,
        "clientErrors": 0,
        "serverErrors": 0,
    }
