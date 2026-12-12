from __future__ import annotations

import asyncio
import functools
import os
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from oidc_fake_idp import FakeIdP, login_body

from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.services import two_factor

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"

RFC_VECTORS = [
    (59, "94287082"),
    (1111111109, "07081804"),
    (1111111111, "14050471"),
    (1234567890, "89005924"),
    (2000000000, "69279037"),
    (20000000000, "65353130"),
]


@pytest.mark.parametrize(("at", "eight_digits"), RFC_VECTORS)
def test_rfc_6238_appendix_b_sha1_vectors(at, eight_digits):
    assert two_factor.current_totp(RFC_SECRET, at=at) == eight_digits[-6:]
    assert two_factor.match_totp_step(RFC_SECRET, eight_digits[-6:], at=at) == at // 30


def test_the_window_is_one_step_either_side_and_no_wider():
    now = 1_700_000_000
    step = now // 30
    for offset in (-1, 0, 1):
        code = two_factor.current_totp(RFC_SECRET, at=now + offset * 30)
        assert two_factor.match_totp_step(RFC_SECRET, code, at=now) == step + offset
    for offset in (-2, 2):
        code = two_factor.current_totp(RFC_SECRET, at=now + offset * 30)
        assert two_factor.match_totp_step(RFC_SECRET, code, at=now) is None


def test_the_secret_is_encrypted_at_rest_and_tampering_is_refused():
    stored = two_factor.encrypt_secret(RFC_SECRET)
    assert RFC_SECRET not in stored
    assert stored.startswith("v1.") and stored.count(".") == 3
    assert two_factor.encrypt_secret(RFC_SECRET) != stored, "a fresh IV every time"
    assert two_factor.decrypt_secret(stored) == RFC_SECRET
    version, iv, tag, body = stored.split(".")
    flipped = ("A" if body[0] != "A" else "B") + body[1:]
    assert two_factor.decrypt_secret(".".join((version, iv, tag, flipped))) is None
    assert two_factor.decrypt_secret("v2." + stored[3:]) is None
    assert two_factor.decrypt_secret(None) is None


def _sign(claims: dict[str, Any]) -> str:
    return jwt.encode(claims, two_factor._challenge_key(), algorithm="HS256")  # noqa: SLF001


_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))
needs_db = pytest.mark.skipif(
    not _LOCAL, reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL"
)

PASSWORD = "a-long-enough-password"
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
RECOVERY = ["ab2c-def3", "gh4j-km5n"]

ON = (
    "password", "replay", "recovery", "cap", "google", "microsoft", "yahoo", "disable",
    "reset-target", "reset-peer", "regen", "no-leak", "expired", "lock", "dataset",
    "lock-recovery", "recovery-budget", "fully-locked", "mail", "lapsed", "window", "concurrent",
    "concurrent-http", "race", "escalate", "decay-25", "decay-23", "spend-disable", "spend-regen",
    "reset-lock", "cancel-on",
)
ADMIN_SLUGS = ("reset-peer", "dataset", "lock")
OFF = ("plain", "enrol", "researcher", "pending", "stale")


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    tag = uuid.uuid4().hex[:8]

    def address(slug: str) -> str:
        return f"tfa-{slug}-{tag}@example.org"

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            now = datetime.now(UTC)
            hashed_password = hash_password(PASSWORD)
            hashed_codes = await two_factor.hash_recovery_codes(RECOVERY)
            encrypted = two_factor.encrypt_secret(SECRET)
            ids: dict[str, str] = {}
            admin = await db.user.create(data={
                "email": address("admin"), "name": "TFA Admin", "role": "ADMIN",
                "passwordHash": hashed_password, "passwordSetAt": now, "authProvider": "LOCAL",
            })
            ids["admin"] = admin.id
            for slug in (*ON, *OFF):
                is_on = slug in ON
                data: dict[str, Any] = {
                    "email": address(slug),
                    "name": f"TFA {slug}",
                    "role": "ADMIN" if slug in ADMIN_SLUGS else "RESEARCHER",
                    "passwordHash": hashed_password,
                    "passwordSetAt": now,
                    "authProvider": "LOCAL",
                }
                if is_on:
                    data |= {
                        "twoFactorEnabled": True,
                        "twoFactorSecret": encrypted,
                        "twoFactorRecoveryCodes": hashed_codes,
                        "twoFactorEnabledAt": now,
                    }
                ids[slug] = (await db.user.create(data=data)).id
            for slug in ("admin", *ON, *OFF):
                await db.accessroster.create(data={
                    "email": address(slug), "status": "ACTIVE", "admitRole": "RESEARCHER",
                    "joinedAt": now,
                })
            return {"ids": ids, "address": address}
        finally:
            await db.disconnect()

    seeded = asyncio.run(seed())
    with TestClient(app) as client:
        seeded["client"] = client
        yield seeded


def _bearer(user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def _password_login(world: dict[str, Any], slug: str) -> Any:
    return world["client"].post(
        "/api/auth/login", json={"email": world["address"](slug), "password": PASSWORD}
    )


def _challenge(response: Any) -> str:
    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {"two_factor_required": True, "challenge_token": body["challenge_token"]}
    assert "accessToken" not in body
    return body["challenge_token"]


def _verify(world: dict[str, Any], token: str, code: str) -> Any:
    return world["client"].post(
        "/api/auth/two-factor/verify", json={"challenge_token": token, "code": code}
    )


def _now_code() -> str:
    return two_factor.current_totp(SECRET)


def _next_code() -> str:
    return two_factor.current_totp(SECRET, at=time.time() + 30)


@needs_db
def test_a_password_sign_in_is_challenged_and_the_code_opens_the_session(world):
    token = _challenge(_password_login(world, "password"))
    response = _verify(world, token, _now_code())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["tokenType"] == "bearer"
    assert body["user"]["id"] == world["ids"]["password"]
    me = world["client"].get("/api/me", headers={"Authorization": f"Bearer {body['accessToken']}"})
    assert me.status_code == 200, me.text
    again = _verify(world, token, _next_code())
    assert again.status_code == 401
    assert again.json()["detail"] == two_factor.CHALLENGE_DEAD_DETAIL


@needs_db
def test_a_challenge_token_is_not_a_session(world):
    token = _challenge(_password_login(world, "expired"))
    response = world["client"].get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


@needs_db
def test_an_expired_or_forged_challenge_is_refused(world):
    past = datetime.now(UTC) - timedelta(seconds=1)
    stale = _sign({"sub": world["ids"]["expired"], "jti": "x", "purpose": "2fa", "exp": past})
    response = _verify(world, stale, _now_code())
    assert response.status_code == 401
    assert response.json()["detail"] == two_factor.CHALLENGE_DEAD_DETAIL
    forged = _sign({
        "sub": world["ids"]["expired"], "jti": "never-issued", "purpose": "2fa",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    })
    assert _verify(world, forged, _now_code()).status_code == 401


@needs_db
def test_a_code_once_accepted_is_refused_for_ever_after(world):
    code = _now_code()
    first = _verify(world, _challenge(_password_login(world, "replay")), code)
    assert first.status_code == 200, first.text
    replayed = _verify(world, _challenge(_password_login(world, "replay")), code)
    assert replayed.status_code == 401
    assert replayed.json()["detail"] == two_factor.WRONG_CODE_DETAIL


@needs_db
def test_a_recovery_code_works_once_however_it_is_typed(world):
    first = _verify(world, _challenge(_password_login(world, "recovery")), " AB2C DEF3 ")
    assert first.status_code == 200, first.text
    status = world["client"].get("/api/auth/two-factor", headers=_bearer(world["ids"]["recovery"]))
    assert status.json()["recovery_codes_remaining"] == 1
    second = _verify(world, _challenge(_password_login(world, "recovery")), RECOVERY[0])
    assert second.status_code == 401
    assert second.json()["detail"] == two_factor.WRONG_CODE_DETAIL


@needs_db
def test_five_wrong_codes_kill_the_challenge(world):
    token = _challenge(_password_login(world, "cap"))
    for _ in range(two_factor.MAX_CHALLENGE_ATTEMPTS):
        wrong = _verify(world, token, "000000" if _now_code() != "000000" else "111111")
        assert wrong.status_code == 401
        assert wrong.json()["detail"] == two_factor.WRONG_CODE_DETAIL
    dead = _verify(world, token, _now_code())
    assert dead.status_code == 401
    assert dead.json()["detail"] == two_factor.CHALLENGE_DEAD_DETAIL
    assert _verify(world, _challenge(_password_login(world, "cap")), _now_code()).status_code == 200


@needs_db
def test_a_google_sign_in_is_challenged(world, monkeypatch):
    from app.api.routes import auth as auth_routes

    email = world["address"]("google")
    monkeypatch.setattr(
        auth_routes,
        "verify_google_token",
        lambda _token: {"email": email, "email_verified": True, "name": "G", "picture": None},
    )
    token = _challenge(world["client"].post("/api/auth/login", json={"googleIdToken": "t"}))
    response = _verify(world, token, _now_code())
    assert response.status_code == 200, response.text
    assert response.json()["user"]["id"] == world["ids"]["google"]


@needs_db
@pytest.mark.parametrize("provider", ["MICROSOFT", "YAHOO"])
def test_a_microsoft_or_yahoo_sign_in_is_challenged(world, monkeypatch, provider):
    slug = provider.lower()
    idp = FakeIdP().install(monkeypatch)
    if provider == "MICROSOFT":
        idp.issue(idp.sign(idp.microsoft_claims(world["address"](slug))))
    else:
        idp.issue(idp.sign(idp.yahoo_claims(world["address"](slug)), alg="ES256"))
    token = _challenge(world["client"].post("/api/auth/login", json=login_body(provider)))
    response = _verify(world, token, _now_code())
    assert response.status_code == 200, response.text
    assert response.json()["user"]["id"] == world["ids"][slug]


@needs_db
def test_setup_enable_status_new_codes_and_disable(world):
    client = world["client"]
    headers = _bearer(world["ids"]["enrol"])
    assert client.get("/api/auth/two-factor", headers=headers).json() == {
        "enabled": False, "pending": False, "recovery_codes_remaining": 0, "enabled_at": None,
    }
    setup = client.post("/api/auth/two-factor/setup", headers=headers)
    assert setup.status_code == 200, setup.text
    body = setup.json()
    assert set(body) == {"secret", "otpauth_uri", "qr_svg"}
    secret = body["secret"]
    assert world["address"]("enrol").replace("@", "%40") in body["otpauth_uri"]
    assert body["qr_svg"].startswith("<svg")
    wrong = "000000" if two_factor.current_totp(secret) != "000000" else "111111"
    refused = client.post("/api/auth/two-factor/enable", json={"code": wrong}, headers=headers)
    assert refused.status_code == 400
    assert client.get("/api/auth/two-factor", headers=headers).json()["enabled"] is False

    enabled = client.post(
        "/api/auth/two-factor/enable", json={"code": two_factor.current_totp(secret)}, headers=headers
    )
    assert enabled.status_code == 200, enabled.text
    codes = enabled.json()["recovery_codes"]
    assert len(codes) == 10
    state = client.get("/api/auth/two-factor", headers=headers).json()
    assert state["enabled"] is True and state["recovery_codes_remaining"] == 10 and state["enabled_at"]
    assert client.post("/api/auth/two-factor/setup", headers=headers).status_code == 409

    fresh = client.post(
        "/api/auth/two-factor/recovery-codes",
        json={"code": two_factor.current_totp(secret, at=time.time() + 30)},
        headers=headers,
    )
    assert fresh.status_code == 200, fresh.text
    new_codes = fresh.json()["recovery_codes"]
    assert set(new_codes).isdisjoint(codes)
    assert client.post(
        "/api/auth/two-factor/disable", json={"code": codes[0]}, headers=headers
    ).status_code == 400

    off = client.post("/api/auth/two-factor/disable", json={"code": new_codes[0]}, headers=headers)
    assert off.status_code == 204, off.text
    assert client.get("/api/auth/two-factor", headers=headers).json()["enabled"] is False
    signed_in = _password_login(world, "enrol")
    assert "accessToken" in signed_in.json()


class _Row:
    def __init__(self, **values: Any) -> None:
        self.__dict__.update(values)


def test_a_pending_setup_is_live_for_fifteen_minutes_and_never_reads_as_on():
    now = datetime.now(UTC)
    fresh = _Row(twoFactorEnabled=False, twoFactorPendingSecret="v1.a.b.c", twoFactorPendingSince=now - timedelta(minutes=14))
    stale = _Row(twoFactorEnabled=False, twoFactorPendingSecret="v1.a.b.c", twoFactorPendingSince=now - timedelta(minutes=16))
    undated = _Row(twoFactorEnabled=False, twoFactorPendingSecret="v1.a.b.c", twoFactorPendingSince=None)
    nothing = _Row(twoFactorEnabled=False, twoFactorPendingSecret=None, twoFactorPendingSince=None)
    on = _Row(twoFactorEnabled=True, twoFactorPendingSecret=None, twoFactorPendingSince=None,
              twoFactorRecoveryCodes=["h"] * 8, twoFactorEnabledAt=now)

    assert two_factor.PENDING_SETUP_MINUTES == 15
    assert two_factor.pending_is_live(fresh, now) is True
    assert two_factor.pending_is_live(stale, now) is False
    assert two_factor.pending_is_live(undated, now) is False, "a key shown before the timestamp existed is abandoned"
    assert two_factor.pending_is_live(nothing, now) is False
    assert two_factor.pending_is_live(on, now) is False
    assert [two_factor.has_stale_pending(row, now) for row in (fresh, stale, undated, nothing, on)] == [
        False, True, True, False, False,
    ]
    status = two_factor.status_of(fresh, now)
    assert status["enabled"] is False and status["pending"] is True, "pending is never on"
    assert two_factor.status_of(stale, now)["pending"] is False
    assert two_factor.status_of(on, now) == {
        "enabled": True, "pending": False, "recovery_codes_remaining": 8, "enabled_at": now,
    }


@needs_db
def test_cancel_never_touches_a_second_factor_that_is_on(world):
    client = world["client"]
    user_id = world["ids"]["cancel-on"]
    headers = _bearer(user_id)
    before = _run(world, _row, user_id)
    assert client.post("/api/auth/two-factor/setup/cancel", headers=headers).status_code == 204
    after = _run(world, _row, user_id)
    assert after.twoFactorEnabled is True
    assert after.twoFactorSecret == before.twoFactorSecret
    assert after.twoFactorRecoveryCodes == before.twoFactorRecoveryCodes
    _challenge(_password_login(world, "cancel-on"))


@needs_db
def test_disable_with_an_authenticator_code(world):
    headers = _bearer(world["ids"]["disable"])
    response = world["client"].post(
        "/api/auth/two-factor/disable", json={"code": _now_code()}, headers=headers
    )
    assert response.status_code == 204, response.text
    assert "accessToken" in _password_login(world, "disable").json()


@needs_db
def test_new_recovery_codes_refuse_a_recovery_code_as_proof(world):
    headers = _bearer(world["ids"]["regen"])
    response = world["client"].post(
        "/api/auth/two-factor/recovery-codes", json={"code": RECOVERY[1]}, headers=headers
    )
    assert response.status_code == 400


@needs_db
def test_an_administrator_resets_it_and_the_persons_sessions_end(world):
    client = world["client"]
    target = world["ids"]["reset-target"]
    old_session = _bearer(target)
    assert client.get("/api/me", headers=old_session).status_code == 200
    response = client.delete(f"/api/users/{target}/two-factor", headers=_bearer(world["ids"]["admin"]))
    assert response.status_code == 200, response.text
    assert response.json()["twoFactorEnabled"] is False
    assert client.get("/api/me", headers=old_session).status_code == 401
    assert "accessToken" in _password_login(world, "reset-target").json()
    again = client.delete(f"/api/users/{target}/two-factor", headers=_bearer(world["ids"]["admin"]))
    assert again.status_code == 409


@needs_db
def test_who_may_reset_somebody_elses_second_factor(world):
    client = world["client"]
    target = world["ids"]["reset-peer"]
    assert client.delete(
        f"/api/users/{target}/two-factor", headers=_bearer(world["ids"]["researcher"])
    ).status_code == 403
    assert client.delete(
        f"/api/users/{target}/two-factor", headers=_bearer(world["ids"]["admin"])
    ).status_code == 403
    assert client.delete(
        f"/api/users/{target}/two-factor", headers=_bearer(target)
    ).status_code == 403
    assert client.delete(
        "/api/users/does-not-exist/two-factor", headers=_bearer(world["ids"]["admin"])
    ).status_code == 404


def _run(world: dict[str, Any], fn: Any, *args: Any, **kwargs: Any) -> Any:
    return world["client"].portal.call(functools.partial(fn, *args, **kwargs))


async def _set(user_id: str, **data: Any) -> None:
    from app.core.deps import invalidate_cached_user

    await db.user.update(where={"id": user_id}, data=data)
    invalidate_cached_user(user_id)


async def _row(user_id: str) -> Any:
    return await db.user.find_unique(where={"id": user_id})


def _wrong() -> str:
    near = {two_factor.current_totp(SECRET, at=time.time() + 30 * k) for k in (-1, 0, 1, 2)}
    return next(code for code in ("000000", "111111", "222222", "333333", "444444") if code not in near)


@pytest.fixture
def unthrottled(monkeypatch):
    from app.api.routes import two_factor as routes

    monkeypatch.setattr(routes, "account_credential_attempt", lambda _user_id: (True, 0.0))


def test_the_lockout_backs_off_and_is_capped_at_an_hour():
    assert two_factor.FAILURE_BUDGET == 10 and two_factor.RECOVERY_FAILURE_BUDGET == 5
    assert two_factor.lockout_duration(0) == timedelta(minutes=15)
    assert two_factor.lockout_duration(1) == timedelta(minutes=30)
    assert two_factor.lockout_duration(2) == timedelta(hours=1)
    assert two_factor.lockout_duration(3) == timedelta(hours=1)
    assert two_factor.lockout_duration(500) == timedelta(hours=1)


def test_no_serializer_carries_a_secret_user_field():
    from app.api.routes import auth as auth_routes, users as users_routes
    from app.core.user_fields import SECRET_USER_FIELDS
    from app.services.records import public_encode

    now = datetime.now(UTC)
    row = {
        "id": "u1",
        "email": "u1@example.org",
        "name": "Meera",
        "twoFactorEnabled": True,
        "twoFactorEnabledAt": now,
        "passwordHash": "$2b$12$" + "x" * 53,
        "passwordIssuerKnown": True,
        "twoFactorSecret": "v1.a.b.c",
        "twoFactorPendingSecret": "v1.d.e.f",
        "twoFactorPendingSince": now,
        "twoFactorRecoveryCodes": ["$2b$12$hash"],
        "twoFactorLastStep": 59_000_000,
        "twoFactorFailedAttempts": 3,
        "twoFactorFailureWindowStartedAt": now,
        "twoFactorLockedUntil": now,
        "twoFactorLockouts": 1,
        "twoFactorRecoveryFailedAttempts": 2,
        "twoFactorRecoveryWindowStartedAt": now,
        "twoFactorRecoveryLockedUntil": now,
        "twoFactorRecoveryLockouts": 1,
    }
    assert set(SECRET_USER_FIELDS) <= set(row), "the fixture must populate every secret field"
    assert two_factor.SECRET_USER_FIELDS is SECRET_USER_FIELDS
    record = {
        "id": "m1",
        "uploadedBy": dict(row),
        "workshop": {"createdBy": dict(row), "assignments": [{"user": dict(row)}]},
    }
    encoded = public_encode(record)

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            found = set(value)
            for nested in value.values():
                found |= keys(nested)
            return found
        if isinstance(value, list):
            return set().union(*(keys(item) for item in value)) if value else set()
        return set()

    leaked = keys(encoded) | set(auth_routes.serialize_user(dict(row))) | set(users_routes.serialize_user(dict(row)))
    assert not leaked & set(SECRET_USER_FIELDS), leaked & set(SECRET_USER_FIELDS)
    assert encoded["uploadedBy"]["twoFactorEnabled"] is True


@needs_db
def test_fresh_challenges_do_not_buy_more_guesses(world, unthrottled):
    stockpiled = _challenge(_password_login(world, "lock"))
    for _ in range(2):
        token = _challenge(_password_login(world, "lock"))
        for _ in range(two_factor.MAX_CHALLENGE_ATTEMPTS):
            assert _verify(world, token, _wrong()).status_code == 401
    row = _run(world, _row, world["ids"]["lock"])
    assert row.twoFactorLockedUntil is not None and row.twoFactorLockouts == 1
    locked = _verify(world, stockpiled, _now_code())
    assert locked.status_code == 429
    assert locked.json()["detail"] == two_factor.TOO_MANY_ATTEMPTS_DETAIL == "Too many attempts. Try again later."
    minted = world["client"].post(
        "/api/datasets/token",
        json={"email": world["address"]("lock"), "password": PASSWORD, "twoFactorCode": _now_code()},
    )
    assert minted.status_code == 429, minted.text


@needs_db
def test_a_six_digit_lock_still_lets_the_owner_in_with_a_recovery_code(world):
    user_id = world["ids"]["lock-recovery"]
    _run(world, _set, user_id, twoFactorLockedUntil=datetime.now(UTC) + timedelta(minutes=10))
    token = _challenge(_password_login(world, "lock-recovery"))
    assert _verify(world, token, _now_code()).status_code == 429
    assert _verify(world, token, RECOVERY[0]).status_code == 200


@needs_db
def test_recovery_codes_have_their_own_smaller_budget(world, unthrottled):
    user_id = world["ids"]["recovery-budget"]
    headers = _bearer(user_id)
    for _ in range(two_factor.RECOVERY_FAILURE_BUDGET):
        response = world["client"].post("/api/auth/two-factor/disable", json={"code": "zzzz-zzzz"}, headers=headers)
        assert response.status_code == 400, response.text
    row = _run(world, _row, user_id)
    assert two_factor.is_locked(row, two_factor.RECOVERY_BUDGET) and row.twoFactorRecoveryLockouts == 1
    assert not two_factor.is_locked(row) and row.twoFactorFailedAttempts == 0
    assert world["client"].post(
        "/api/auth/two-factor/disable", json={"code": RECOVERY[0]}, headers=headers
    ).status_code == 429
    assert world["client"].post(
        "/api/auth/two-factor/recovery-codes", json={"code": _now_code()}, headers=headers
    ).status_code == 200


@needs_db
def test_a_burst_of_concurrent_wrong_codes_gets_only_the_budget(world, monkeypatch, caplog):
    checked: list[str] = []

    async def counting(user: Any, code: str, *, allow_recovery: bool = True) -> None:
        checked.append(code)
        await asyncio.sleep(0)
        return

    monkeypatch.setattr(two_factor, "verify_second_factor", counting)
    user_id = world["ids"]["concurrent"]

    async def burst() -> list[Any]:
        row = await _row(user_id)
        return await asyncio.gather(
            *(two_factor.check_second_factor(row, _wrong()) for _ in range(30)), return_exceptions=True
        )

    with caplog.at_level("WARNING"):
        outcomes = _run(world, burst)
    assert len(checked) == two_factor.FAILURE_BUDGET, outcomes
    assert sum(isinstance(o, two_factor.SecondFactorLocked) for o in outcomes) == 30 - two_factor.FAILURE_BUDGET
    row = _run(world, _row, user_id)
    assert row.twoFactorLockouts == 1 and two_factor.is_locked(row)
    assert sum("AUDIT two-factor locked" in r.getMessage() for r in caplog.records) == 1


@needs_db
def test_a_success_keeps_wrong_codes_that_raced_it(world):
    user_id = world["ids"]["race"]
    _run(world, _set, user_id, twoFactorFailedAttempts=6, twoFactorFailureWindowStartedAt=datetime.now(UTC))

    async def race() -> None:
        mine = await two_factor.claim_attempt_slot(user_id)
        await two_factor.claim_attempt_slot(user_id)
        await two_factor.claim_attempt_slot(user_id)
        await two_factor.settle_success(user_id, mine)

    _run(world, race)
    assert _run(world, _row, user_id).twoFactorFailedAttempts == 8


@needs_db
@pytest.mark.parametrize("path", ["/api/auth/two-factor/disable", "/api/auth/two-factor/recovery-codes"])
def test_disable_and_recovery_codes_spend_the_same_budget(world, unthrottled, path):
    slug = "spend-disable" if path.endswith("disable") else "spend-regen"
    headers = _bearer(world["ids"][slug])
    for _ in range(two_factor.FAILURE_BUDGET):
        assert world["client"].post(path, json={"code": _wrong()}, headers=headers).status_code == 400
    refused = world["client"].post(path, json={"code": _now_code()}, headers=headers)
    assert refused.status_code == 429
    assert refused.json()["detail"] == two_factor.TOO_MANY_ATTEMPTS_DETAIL
    assert _run(world, _row, world["ids"][slug]).twoFactorEnabled is True


@needs_db
def test_an_administrators_reset_clears_the_lock(world):
    user_id = world["ids"]["reset-lock"]
    _run(
        world, _set, user_id,
        twoFactorLockedUntil=datetime.now(UTC) + timedelta(hours=1),
        twoFactorLockouts=3,
        twoFactorFailedAttempts=4,
        twoFactorRecoveryLockedUntil=datetime.now(UTC) + timedelta(hours=1),
    )
    response = world["client"].delete(f"/api/users/{user_id}/two-factor", headers=_bearer(world["ids"]["admin"]))
    assert response.status_code == 200, response.text
    row = _run(world, _row, user_id)
    assert (row.twoFactorLockedUntil, row.twoFactorLockouts, row.twoFactorFailedAttempts) == (None, 0, 0)
    assert row.twoFactorRecoveryLockedUntil is None


@needs_db
def test_the_dataset_token_asks_for_the_second_factor_too(world):
    from app.api.routes.datasets import DATASET_TOKEN_NEEDS_CODE_DETAIL

    client = world["client"]
    body = {"email": world["address"]("dataset"), "password": PASSWORD}
    no_code = client.post("/api/datasets/token", json=body)
    assert no_code.status_code == 401, no_code.text
    assert no_code.json()["detail"] == DATASET_TOKEN_NEEDS_CODE_DETAIL
    refused = client.post("/api/datasets/token", json={**body, "twoFactorCode": _wrong()})
    assert refused.status_code == 401
    assert refused.json()["detail"] == two_factor.WRONG_CODE_DETAIL
    minted = client.post("/api/datasets/token", json={**body, "twoFactorCode": _now_code()})
    assert minted.status_code == 200, minted.text
    assert minted.json()["accessToken"]
