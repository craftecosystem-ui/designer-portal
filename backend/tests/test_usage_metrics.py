import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

import app.core.db as core_db
from app.api.routes import usage as usage_routes
from app.core import deps
from app.services import usage

TEMPLATE = "/design-workshops/{workshop_id}"
SINCE = datetime(2026, 8, 1, tzinfo=UTC)
UNTIL = datetime(2026, 8, 4, tzinfo=UTC)

SUBJECT_ID = "ckv9r2m4x0001qz8h3n7d2f5g"


class _RawQueries:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.timeline: list[dict[str, Any]] = []
        self.latency: list[dict[str, Any]] = []
        self.clients: list[dict[str, Any]] = []

    async def __call__(self, query: str, *args: Any) -> list[dict[str, Any]]:
        self.calls.append((query, args))
        if "date_trunc" in query:
            return self.timeline
        if "percentile_cont" in query:
            return self.latency
        if '"clientApp"' in query:
            return self.clients
        raise AssertionError(f"unstubbed raw statement: {query[:120]}")


class _EventTable:
    def __init__(self) -> None:
        self.groups: list[dict[str, Any]] = []
        self.rows: list[Any] = []
        self.find_many_calls: list[dict[str, Any]] = []

    async def group_by(self, **kwargs: Any) -> list[dict[str, Any]]:
        by = kwargs.get("by") or []
        return [group for group in self.groups if all(key in group for key in by)]

    async def find_many(self, **kwargs: Any) -> list[Any]:
        self.find_many_calls.append(kwargs)
        take = kwargs.get("take") or len(self.rows)
        skip = kwargs.get("skip") or 0
        return self.rows[skip : skip + take]

    async def create_many(self, data: Any) -> int:
        return len(list(data))

    async def delete_many(self, **_: Any) -> int:
        return 0


class _UserTable:
    def __init__(self) -> None:
        self.rows: dict[str, Any] = {}

    async def find_unique(self, *, where: dict[str, Any]) -> Any:
        return self.rows.get(str(where.get("id")))


def _event(index: int, *, at: datetime, status: int = 200) -> Any:
    return SimpleNamespace(
        id=f"e-{index}",
        routeTemplate=TEMPLATE,
        method="GET",
        statusCode=status,
        durationMs=10 * index,
        clientApp="web",
        consentState="GRANTED",
        createdAt=at,
    )


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> Iterator[SimpleNamespace]:
    raw = _RawQueries()
    events = _EventTable()
    users = _UserTable()
    fake_db = SimpleNamespace(query_raw=raw, usageevent=events, user=users)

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
    yield SimpleNamespace(raw=raw, events=events, users=users)
    usage.reset_buffer()
    usage.register_known_templates(())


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


def _range(since: datetime = SINCE, until: datetime = UNTIL) -> dict[str, str]:
    return {"from": since.isoformat(), "to": until.isoformat()}


async def _get(application: FastAPI, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=application, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://usage.test") as client:
        return await client.get(path, **kwargs)


def _bucket(label: str, **overrides: Any) -> dict[str, Any]:
    row = {
        "bucket": label,
        "requests": 10,
        "ok": 9,
        "client_errors": 1,
        "server_errors": 0,
        "identified_users": 9,
    }
    row.update(overrides)
    return row


async def test_the_timeline_fills_empty_buckets_with_zero_and_withholds_thin_ones(
    store: SimpleNamespace, caller: dict[str, Any]
) -> None:
    caller["user"] = SimpleNamespace(id="a-1", role="ADMIN")
    store.raw.timeline = [
        _bucket("2026-08-01T00:00:00Z", requests=40, ok=38, server_errors=2, identified_users=9),
        _bucket("2026-08-03T00:00:00Z", requests=6, identified_users=2),
    ]

    response = await _get(
        _read_app(), "/usage/timeline", params={**_range(), "template": TEMPLATE, "bucket": "day"}
    )

    assert response.status_code == 200, response.text
    series = response.json()["series"]
    assert [entry["bucket"] for entry in series] == [
        "2026-08-01T00:00:00Z",
        "2026-08-02T00:00:00Z",
        "2026-08-03T00:00:00Z",
    ], "the half-open window spans three days and every one of them is emitted"

    busy, empty, thin = series
    assert busy["requests"] == 40
    assert busy["clientErrors"] == 1 and busy["serverErrors"] == 2
    assert busy["errorRate"] == round(3 / 40, 4), (
        "BOTH bands count. A rate over 5xx alone would report a screen answering 403 to everybody "
        "as perfectly healthy, which is the one shape of breakage this record exists to surface."
    )
    assert busy["withheld"] is False

    assert empty["requests"] == 0, "a day with no traffic is a zero, not a gap"
    assert empty["withheld"] is False
    assert empty["errorRate"] is None, (
        "0/0 is not 'nothing went wrong', it is 'nothing happened'. A line drawn through a zero here "
        "puts a reassuring flat rate across every outage in which this API answered nothing at all."
    )

    assert thin["withheld"] is True
    assert thin["requests"] is None and thin["errorRate"] is None, (
        "a refusal and never a zero: null coerces to 0 through arithmetic and through ??"
    )
    assert str(usage.MIN_IDENTIFIED_USERS_FOR_ROUTE) in thin["withheldBecause"]


@pytest.mark.parametrize(
    "path", ["/usage/timeline", "/usage/latency", "/usage/clients", "/usage/screens"]
)
async def test_every_new_aggregate_states_its_caps_and_is_refused_to_a_designer(
    store: SimpleNamespace, caller: dict[str, Any], path: str
) -> None:
    caller["user"] = SimpleNamespace(id="d-1", role="DESIGNER")
    application = _read_app()

    refused = await _get(application, path, params={**_range(), "template": TEMPLATE})
    assert refused.status_code == 403
    assert "Yours is in Settings" in refused.json()["detail"]

    caller["user"] = SimpleNamespace(id="a-1", role="ADMIN")
    allowed = await _get(application, path, params={**_range(), "template": TEMPLATE})
    assert allowed.status_code == 200, allowed.text
    limits = allowed.json()["limits"]
    assert limits["maxWindowDays"] == usage.MAX_RANGE_DAYS
    assert limits["maxRoutesPerRequest"] == usage.MAX_TEMPLATES_PER_QUERY
    assert limits["minimumIdentifiedUsers"] == usage.MIN_IDENTIFIED_USERS_FOR_ROUTE
    assert allowed.json()["window"]["maxDays"] == usage.MAX_RANGE_DAYS


@pytest.mark.parametrize("role", ["DESIGNER", "PROFESSOR", "INSPECTOR", "ADMIN"])
async def test_the_account_trail_refuses_every_rank_below_master_admin(
    store: SimpleNamespace, caller: dict[str, Any], role: str
) -> None:
    caller["user"] = SimpleNamespace(id="who-1", role=role)
    store.users.rows[SUBJECT_ID] = SimpleNamespace(id=SUBJECT_ID, usageConsent="GRANTED")

    response = await _get(
        _read_app(), f"/usage/accounts/{SUBJECT_ID}/trail", params=_range()
    )

    assert response.status_code == 403, response.text
    detail = response.json()["detail"]
    assert "master admin" in detail
    assert "yours is in Settings" in detail, "the refusal names where the subject can read it"
    assert store.events.find_many_calls == [], "refused before any query"


@pytest.mark.parametrize(
    ("state", "phrase"),
    [
        ("REFUSED", "declined to have their use of the platform recorded"),
        ("SOMETHING_UNREADABLE", "declined to have their use of the platform recorded"),
    ],
)
async def test_the_account_trail_refuses_a_non_consenting_subject_with_a_sentence(
    store: SimpleNamespace, caller: dict[str, Any], state: str, phrase: str
) -> None:
    caller["user"] = SimpleNamespace(id="m-1", role="MASTER_ADMIN")
    store.users.rows[SUBJECT_ID] = SimpleNamespace(id=SUBJECT_ID, usageConsent=state)

    response = await _get(
        _read_app(), f"/usage/accounts/{SUBJECT_ID}/trail", params=_range()
    )

    assert response.status_code == 409, response.text
    assert phrase in response.json()["detail"]
    assert store.events.find_many_calls == [], "no trail was read"


async def test_the_master_admin_reads_a_consenting_subject_and_the_rows_carry_their_own_consent(
    store: SimpleNamespace, caller: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    caller["user"] = SimpleNamespace(id="m-1", role="MASTER_ADMIN")
    store.users.rows[SUBJECT_ID] = SimpleNamespace(
        id=SUBJECT_ID,
        usageConsent="GRANTED",
        usageConsentAt=None,
        usageConsentBasis="REQUIRED_AT_SIGN_IN",
        usageConsentVersion=usage.NOTICE_VERSION,
    )
    store.events.rows = [_event(index, at=SINCE + timedelta(hours=index)) for index in range(2)]

    with caplog.at_level("INFO", logger="app.api.routes.usage"):
        response = await _get(
            _read_app(), f"/usage/accounts/{SUBJECT_ID}/trail", params=_range()
        )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["userId"] == SUBJECT_ID
    assert body["readBy"] == "m-1"
    assert body["subjectConsent"]["state"] == "GRANTED"
    assert body["subjectConsent"]["basis"] == "REQUIRED_AT_SIGN_IN"
    assert all(event["consentState"] == "GRANTED" for event in body["events"])
    assert any("one person's activity, not a total" in note for note in body["notes"])
    assert any("Small numbers are not hidden here" in note for note in body["notes"]), (
        "there is no group to hide in when the subject is named in the URL, and the response says "
        "so rather than leaving a reader to wonder whether the figures were suppressed"
    )
    logged = [record.getMessage() for record in caplog.records]
    assert any("read the request trail of" in line for line in logged), (
        "the read left no trace at all"
    )
    assert any("m-1" in line and SUBJECT_ID in line for line in logged), (
        "the log line has to name both the reader and the subject, because 'who read whose' is the "
        "only question anybody comes to it with"
    )
