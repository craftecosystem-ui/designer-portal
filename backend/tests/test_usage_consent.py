import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import Request

import app.core.db as core_db
from app.api.routes import auth as auth_routes
from app.core import deps
from app.core.security import hash_password
from app.schemas.auth import LoginRequest
from app.services import usage

_SIGN_IN_REQUEST = Request({"type": "http", "client": ("203.0.113.9", 443), "headers": []})

USER_ID = "ckv9r2m4x0001qz8h3n7d2f5g"

NOW = datetime(2026, 8, 30, 12, 0, tzinfo=UTC)

_FIXTURE_PASSWORD_HASH = hash_password("a-designer-password")


class _UserTable:
    def __init__(self, row: Any) -> None:
        self.row = row
        self.updates: list[dict[str, Any]] = []

    async def update(self, *, where: dict[str, Any], data: dict[str, Any]) -> Any:
        self.updates.append({"where": dict(where), "data": dict(data)})
        for key, value in data.items():
            setattr(self.row, key, value)
        return self.row

    async def find_unique(self, *, where: dict[str, Any]) -> Any:
        for key in ("id", "email"):
            if key in where:
                return self.row if where[key] == getattr(self.row, key, None) else None
        return None

    async def find_first(self, **_: Any) -> Any:
        return self.row


class _ConsentDecisionTable:
    def __init__(self) -> None:
        self.rows: list[Any] = []

    async def create(self, *, data: dict[str, Any]) -> Any:
        row = SimpleNamespace(id=f"d-{len(self.rows)}", createdAt=NOW, **data)
        self.rows.append(row)
        return row

    async def find_many(self, **kwargs: Any) -> list[Any]:
        wanted = (kwargs.get("where") or {}).get("userId")
        rows = [row for row in self.rows if getattr(row, "userId", None) == wanted]
        return list(reversed(rows))[: kwargs.get("take") or 50]


class _EventTable:
    def __init__(self) -> None:
        self.batches: list[list[dict[str, Any]]] = []
        self.deletes: list[dict[str, Any]] = []
        self.stored = 0

    async def create_many(self, data: Any) -> int:
        rows = list(data)
        self.batches.append(rows)
        return len(rows)

    async def delete_many(self, *, where: dict[str, Any]) -> int:
        self.deletes.append(dict(where))
        deleted, self.stored = self.stored, 0
        return deleted

    @property
    def rows(self) -> list[dict[str, Any]]:
        return [row for batch in self.batches for row in batch]


def _account(**overrides: Any) -> Any:
    row = SimpleNamespace(
        id=USER_ID,
        email="designer@example.org",
        name="A Designer",
        role="DESIGNER",
        passwordHash=_FIXTURE_PASSWORD_HASH,
        usageConsent="NOT_RECORDED",
        usageConsentAt=None,
        usageConsentBasis=None,
        usageConsentVersion=None,
    )
    for key, value in overrides.items():
        setattr(row, key, value)
    return row


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch) -> Iterator[SimpleNamespace]:
    users = _UserTable(_account())
    decisions = _ConsentDecisionTable()
    events = _EventTable()
    fake_db = SimpleNamespace(user=users, usageconsentdecision=decisions, usageevent=events)

    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", fake_db)
    for module in list(sys.modules.values()):
        if (
            getattr(module, "__name__", "").startswith("app.")
            and getattr(module, "db", None) is real_db
        ):
            monkeypatch.setattr(module, "db", fake_db)

    monkeypatch.setattr(usage, "_WITHDRAWAL_HOOKS", [])
    usage.reset_buffer()
    usage.register_known_templates(())
    yield SimpleNamespace(users=users, decisions=decisions, events=events, db=fake_db)
    usage.reset_buffer()
    usage.register_known_templates(())


async def test_not_recorded_is_refused_as_a_decision_with_the_next_move_in_the_sentence(
    store: SimpleNamespace,
) -> None:
    with pytest.raises(usage.UsageRuleViolation) as refusal:
        usage.consent_decision_plans(
            user_id=USER_ID,
            decision=usage.UsageConsent.NOT_RECORDED,
            basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
            notice_version=usage.NOTICE_VERSION,
            at=NOW,
        )

    assert "REFUSED" in str(refusal.value)
    assert store.users.updates == [], "nothing was written"


async def test_a_consent_may_not_be_written_onto_the_observations_themselves(
    store: SimpleNamespace,
) -> None:
    with pytest.raises(usage.UsageRuleViolation) as refusal:
        usage.ConsentWritePlan(
            table=usage.OBSERVATION_TABLE,
            operation=usage.ConsentOperation.UPDATE,
            where={"id": USER_ID},
            data={"consentState": "GRANTED"},
        )

    assert usage.OBSERVATION_TABLE in str(refusal.value)
    assert "User" in str(refusal.value), "the refusal names where it should have been written"

    with pytest.raises(usage.UsageRuleViolation):
        usage._consent_model(usage.OBSERVATION_TABLE)


async def test_a_clock_in_the_future_is_refused_rather_than_quietly_corrected(
    store: SimpleNamespace,
) -> None:
    with pytest.raises(usage.UsageRuleViolation) as refusal:
        usage.consent_decision_plans(
            user_id=USER_ID,
            decision=usage.UsageConsent.GRANTED,
            basis=usage.UsageConsentBasis.REQUIRED_AT_SIGN_IN,
            notice_version=usage.NOTICE_VERSION,
            at=NOW,
            recorded_at=NOW + timedelta(days=30),
        )

    detail = str(refusal.value)
    assert "in the future" in detail
    assert "Set the correct date and time on your device" in detail

    plans = usage.consent_decision_plans(
        user_id=USER_ID,
        decision=usage.UsageConsent.GRANTED,
        basis=usage.UsageConsentBasis.REQUIRED_AT_SIGN_IN,
        notice_version=usage.NOTICE_VERSION,
        at=NOW,
        recorded_at=NOW + timedelta(minutes=5),
    )
    assert plans.decision.data["recordedAt"] == NOW + timedelta(minutes=5)
    assert plans.account.data[usage.CONSENT_AT_ATTRIBUTE] == NOW + timedelta(minutes=5), (
        "what lands on the account is when the PERSON answered, not when the server heard it"
    )


async def test_a_withdrawal_stops_collection_empties_the_buffer_and_deletes_what_was_stored(
    store: SimpleNamespace,
) -> None:
    usage.record_event(
        route_template="/design-workshops/{workshop_id}",
        method="GET",
        status_code=200,
        duration_ms=12,
        user_id=USER_ID,
        consent=usage.UsageConsent.GRANTED,
    )
    assert usage.buffer_stats()["buffered"] == 1
    store.events.stored = 7

    outcome = await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.REFUSED,
        basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
        notice_version=usage.NOTICE_VERSION,
        at=NOW,
    )

    assert store.users.updates[0]["data"][usage.CONSENT_ATTRIBUTE] == "REFUSED"
    assert outcome.withdrawal is not None
    assert outcome.withdrawal.buffered_dropped == 1, "observed and not yet written: thrown away"
    assert outcome.withdrawal.stored_deleted == 7
    assert outcome.withdrawal.stored_delete_ran is True
    assert store.events.deletes == [{"userId": USER_ID}], (
        "the delete names the account, and there is no update blanking userId anywhere"
    )
    assert usage.buffer_stats()["buffered"] == 0
    assert usage.is_withdrawn(USER_ID) is True

    assert (
        usage.record_event(
            route_template="/design-workshops/{workshop_id}",
            method="GET",
            status_code=200,
            duration_ms=12,
            user_id=USER_ID,
            consent=usage.UsageConsent.GRANTED,
        )
        is False
    )


async def test_a_withdrawal_does_not_erase_the_answer_the_collection_was_made_under(
    store: SimpleNamespace,
) -> None:
    await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.GRANTED,
        basis=usage.UsageConsentBasis.REQUIRED_AT_SIGN_IN,
        notice_version=usage.NOTICE_VERSION,
        at=NOW,
    )
    await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.REFUSED,
        basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
        notice_version=usage.NOTICE_VERSION,
        at=NOW + timedelta(days=6),
        note="I would rather not.",
    )

    assert usage.resolve_consent(store.users.row) is usage.UsageConsent.REFUSED
    history = [
        usage.consent_decision_payload(row)
        for row in await usage.consent_history(USER_ID)
    ]
    assert [entry["decision"] for entry in history] == ["REFUSED", "GRANTED"], "newest first"
    assert [entry["basis"] for entry in history] == [
        "OFFERED_IN_SETTINGS",
        "REQUIRED_AT_SIGN_IN",
    ], (
        "the withdrawal was a free choice and the grant was a turnstile. A history that cannot "
        "distinguish them cannot say whether anybody was ever asked freely."
    )
    assert history[0]["note"] == "I would rather not."


async def test_agreeing_again_after_a_withdrawal_actually_resumes_recording(
    store: SimpleNamespace,
) -> None:
    await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.REFUSED,
        basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
        notice_version=usage.NOTICE_VERSION,
        at=NOW,
    )
    assert usage.is_withdrawn(USER_ID) is True

    await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.GRANTED,
        basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
        notice_version=usage.NOTICE_VERSION,
        at=NOW + timedelta(days=1),
    )

    assert usage.is_withdrawn(USER_ID) is False
    recorded = usage.record_event(
        route_template="/design-workshops/{workshop_id}",
        method="GET",
        status_code=200,
        duration_ms=12,
        user_id=USER_ID,
        consent=usage.UsageConsent.GRANTED,
    )
    assert recorded is True
    row = next(iter(usage._BUFFER))
    assert row["userId"] == USER_ID
    assert row["consentState"] == "GRANTED"


async def test_a_refusal_is_not_asked_again_and_costs_the_account_nothing(
    store: SimpleNamespace,
) -> None:
    await usage.record_consent(
        user_id=USER_ID,
        decision=usage.UsageConsent.REFUSED,
        basis=usage.UsageConsentBasis.OFFERED_IN_SETTINGS,
        notice_version=usage.NOTICE_VERSION,
        at=NOW,
    )
    gate = usage.consent_gate(store.users.row)

    assert gate["state"] == "REFUSED"
    assert gate["required"] is False
    assert "Everything else works as normal" in gate["reason"]


@pytest.fixture
def sign_in(monkeypatch: pytest.MonkeyPatch, store: SimpleNamespace) -> Iterator[dict[str, Any]]:
    async def _admits(_email: str, *, is_master: bool) -> Any:
        return SimpleNamespace(status="ACTIVE")

    async def _noop(*_args: Any, **_kwargs: Any) -> Any:
        return None

    monkeypatch.setattr(auth_routes, "assert_access_admits", _admits)
    monkeypatch.setattr(auth_routes, "assert_roster_admits", _noop)
    monkeypatch.setattr(auth_routes, "mark_roster_seen", _noop)
    monkeypatch.setattr(auth_routes, "ensure_empanelled", _noop)
    monkeypatch.setattr(auth_routes.access_roster, "mark_access_seen", _noop)
    monkeypatch.setattr(auth_routes.access_roster, "admits", lambda _row: True)
    monkeypatch.setattr(auth_routes, "verify_password", lambda _raw, _hash: True)
    monkeypatch.setattr(auth_routes, "verify_password_or_decoy", lambda _raw, _hash: True)
    monkeypatch.setattr(
        auth_routes, "create_access_token", lambda **_kwargs: "a-real-looking-token"
    )
    yield {}


async def test_the_sign_in_gate_cannot_lock_out_the_break_glass_master_admin(
    store: SimpleNamespace, sign_in: dict[str, Any]
) -> None:
    master = _account(
        id="master-1",
        email="master@example.org",
        role="MASTER_ADMIN",
        usageConsent="NOT_RECORDED",
    )
    store.users.row = master

    answer = await auth_routes.login(
        LoginRequest(email=master.email, password="a-password"), _SIGN_IN_REQUEST
    )

    assert answer["accessToken"] == "a-real-looking-token"
    assert answer["user"]["role"] == "MASTER_ADMIN"
    assert answer["user"][auth_routes.USAGE_CONSENT_GATE_KEY]["required"] is True
    assert deps.is_break_glass_master(master) is True
