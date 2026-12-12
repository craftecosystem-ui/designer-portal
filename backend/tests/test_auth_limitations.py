from __future__ import annotations

import asyncio
import base64
import functools
import os
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import needs_db
from oidc_fake_idp import FakeIdP, login_body

from app.core.config import get_settings
from app.core.db import db
from app.core.deps import password_credential
from app.core.security import create_access_token
from app.scale import rate_limit
from app.services import mailer, two_factor

SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def _new_key() -> str:
    return base64.b64encode(os.urandom(32)).decode("ascii")


@pytest.fixture
def keys(monkeypatch):
    settings = get_settings()

    def configure(current: str | None, previous: str | None = None) -> None:
        monkeypatch.setattr(settings, "two_factor_encryption_key", current)
        monkeypatch.setattr(settings, "two_factor_previous_keys", previous)

    configure(None, None)
    return configure


def test_with_a_key_values_carry_its_id_and_survive_a_jwt_secret_rotation(keys, monkeypatch):
    key = _new_key()
    keys(key)
    stored = two_factor.encrypt_secret(SECRET)
    kid = two_factor.key_id(two_factor.parse_key(key))
    assert stored.startswith(f"v2:{kid}.") and stored.count(".") == 3
    assert SECRET not in stored
    monkeypatch.setattr(get_settings(), "jwt_secret", "a-rotated-jwt-secret-" + "x" * 40)
    assert two_factor.decrypt_secret(stored) == SECRET, "JWT_SECRET no longer touches the key"


def test_legacy_ciphertext_still_opens_once_a_key_is_set_and_moves_to_it(keys):
    legacy = two_factor.encrypt_secret(SECRET)
    keys(_new_key())
    assert two_factor.decrypt_secret(legacy) == SECRET
    assert not two_factor.is_current(legacy)
    moved = two_factor.reencrypted(legacy)
    assert moved is not None and moved.startswith("v2:")
    assert two_factor.decrypt_secret(moved) == SECRET
    assert two_factor.reencrypted(moved) is None, "already current: nothing to do"


def test_rotation_with_previous_keys(keys):
    old, new = _new_key(), _new_key()
    keys(old)
    under_old = two_factor.encrypt_secret(SECRET)

    keys(new, previous=f"{_new_key()}, {old}")
    assert two_factor.decrypt_secret(under_old) == SECRET, "a previous key still opens its values"
    assert not two_factor.is_current(under_old)
    under_new = two_factor.reencrypted(under_old)
    assert under_new is not None and two_factor.is_current(under_new)

    keys(new)
    assert two_factor.decrypt_secret(under_old) is None, "dropped too early: unreadable, not a 500"
    assert two_factor.decrypt_secret(under_new) == SECRET


def test_a_value_cannot_be_relabelled_to_another_key(keys):
    first, second = _new_key(), _new_key()
    keys(first, previous=second)
    stored = two_factor.encrypt_secret(SECRET)
    _label, rest = stored.split(".", 1)
    other = two_factor.key_id(two_factor.parse_key(second))
    assert two_factor.decrypt_secret(f"v2:{other}.{rest}") is None
    version, iv, tag, body = stored.split(".")
    flipped = ("A" if body[0] != "A" else "B") + body[1:]
    assert two_factor.decrypt_secret(".".join((version, iv, tag, flipped))) is None


def _census(**counts: int):
    async def census() -> two_factor.EncryptionCensus:
        values = {"enabled": 0, "current": 0, "previous": 0, "legacy": 0, "unreadable": 0}
        values.update(counts)
        return two_factor.EncryptionCensus(**values)

    return census


def test_boot_fails_loudly_when_the_key_is_required_and_missing(keys, monkeypatch):
    monkeypatch.setattr(get_settings(), "two_factor_key_required", True)
    monkeypatch.setattr(two_factor, "encryption_census", _census(enabled=2, current=2))
    with pytest.raises(RuntimeError, match="TWO_FACTOR_ENCRYPTION_KEY is not set"):
        asyncio.run(two_factor.check_keys_at_boot())
    monkeypatch.setattr(two_factor, "encryption_census", _census())
    asyncio.run(two_factor.check_keys_at_boot())


ACCOUNTS: dict[str, tuple[str, bool]] = {
    "fresh": ("GOOGLE", False),
    "stale": ("GOOGLE", False),
    "mismatch": ("GOOGLE", False),
    "microsoft": ("MICROSOFT", False),
    "microsoftStale": ("MICROSOFT", False),
    "twoStep": ("GOOGLE", True),
    "budget": ("GOOGLE", True),
    "rekey": ("GOOGLE", True),
    "backfillA": ("GOOGLE", True),
    "backfillB": ("GOOGLE", True),
    "yahoo": ("YAHOO", False),
    "ordering": ("GOOGLE", True),
    "microsoftTwoStep": ("MICROSOFT", True),
    "locked": ("GOOGLE", True),
}


_SEEDED_SEALED: dict[str, Any] = {
    "email": {"startswith": "authlim-"},
    "OR": [{"twoFactorSecret": {"startswith": "v2:"}}, {"twoFactorPendingSecret": {"startswith": "v2:"}}],
}
_UNSEALED: dict[str, Any] = {"twoFactorSecret": None, "twoFactorPendingSecret": None, "twoFactorEnabled": False}


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]

    def address(slug: str) -> str:
        return f"authlim-{slug.lower()}-{stamp}@example.org"

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            await db.user.update_many(where=_SEEDED_SEALED, data=_UNSEALED)
            now = datetime.now(UTC)
            people: dict[str, Any] = {}
            for slug, (provider, two_step) in ACCOUNTS.items():
                data: dict[str, Any] = {
                    "email": address(slug),
                    "name": f"AuthLim {slug}",
                    "role": "RESEARCHER",
                    "passwordHash": None,
                    "authProvider": provider,
                }
                if two_step:
                    data |= {
                        "twoFactorEnabled": True,
                        "twoFactorSecret": two_factor.encrypt_secret(SECRET),
                        "twoFactorEnabledAt": now,
                    }
                people[slug] = await db.user.create(data=data)
                await db.accessroster.create(
                    data={
                        "email": address(slug),
                        "status": "ACTIVE",
                        "admitRole": "RESEARCHER",
                        "joinedAt": now,
                        "notes": "Seeded by tests/test_auth_limitations.py.",
                    }
                )
            return people
        finally:
            await db.disconnect()

    if get_settings().two_factor_encryption_key:
        pytest.skip("the seed writes legacy values; run without TWO_FACTOR_ENCRYPTION_KEY set")
    people = asyncio.run(seed())
    with TestClient(app) as client:
        yield {"client": client, "people": people, "address": address}
        _read(client, db.user.update_many, where=_SEEDED_SEALED, data=_UNSEALED)


@pytest.fixture
def mail_on(monkeypatch):
    monkeypatch.setattr(mailer, "mail_configured", lambda settings=None: True)


def _read(client: Any, call: Any, **kwargs: Any) -> Any:
    return client.portal.call(functools.partial(call, **kwargs))


def _as(world: dict[str, Any], slug: str) -> dict[str, str]:
    person = world["people"][slug]
    token = create_access_token(subject=person.id, credential=password_credential(person))
    return {"Authorization": f"Bearer {token}"}


def _google(monkeypatch: Any, email: str, *, age_seconds: int = 0, verified: bool = True) -> dict[str, str]:
    from app.api.routes import auth as auth_routes

    claims = {"email": email, "email_verified": verified, "iat": int(time.time()) - age_seconds, "sub": "g-1"}
    monkeypatch.setattr(auth_routes, "verify_google_token", lambda _token: claims)
    return {"googleIdToken": "a-google-id-token"}


def _first_password(world: dict[str, Any], slug: str, **body: Any) -> Any:
    return world["client"].post(
        "/api/auth/change-password",
        json={"newPassword": f"first-password-{slug}-1", **body},
        headers=_as(world, slug),
    )


def _row(world: dict[str, Any], slug: str) -> Any:
    return _read(world["client"], db.user.find_unique, where={"id": world["people"][slug].id})


@needs_db
def test_a_stale_google_token_is_refused(world, monkeypatch):
    refused = _first_password(
        world, "stale", **_google(monkeypatch, world["address"]("stale"), age_seconds=6 * 60)
    )
    assert refused.status_code == 400
    assert refused.headers.get("x-confirm-provider") == "GOOGLE"
    assert _row(world, "stale").passwordHash is None


@needs_db
def test_a_google_token_for_another_mailbox_is_refused(world, monkeypatch):
    other = _google(monkeypatch, "somebody-else@example.org")
    refused = _first_password(world, "mismatch", **other)
    assert refused.status_code == 400
    assert refused.headers.get("x-confirm-provider") == "GOOGLE"
    unverified = _google(monkeypatch, world["address"]("mismatch"), verified=False)
    assert _first_password(world, "mismatch", **unverified).status_code == 400
    assert _row(world, "mismatch").passwordHash is None


@needs_db
def test_a_fresh_google_token_sets_the_password_and_tells_the_owner(world, monkeypatch, mail_on):
    answer = _first_password(world, "fresh", **_google(monkeypatch, world["address"]("fresh")))
    assert answer.status_code == 200, answer.text
    assert answer.headers.get("x-session-token")
    assert _row(world, "fresh").passwordHash is not None
    kinds = [
        row.kind
        for row in _read(
            world["client"], db.emailmessage.find_many, where={"toAddress": world["address"]("fresh")}
        )
    ]
    assert mailer.PASSWORD_ADDED in kinds


@needs_db
def test_a_stale_or_mismatched_microsoft_code_is_refused(world, monkeypatch):
    idp = FakeIdP().install(monkeypatch)
    old = int(time.time()) - 10 * 60
    idp.issue(idp.sign(idp.microsoft_claims(world["address"]("microsoftStale"), iat=old, nbf=old)))
    stale = _first_password(world, "microsoftStale", **login_body("MICROSOFT"))
    assert stale.status_code == 400
    assert stale.headers.get("x-confirm-provider") == "MICROSOFT"
    idp.issue(idp.sign(idp.microsoft_claims("another-person@example.org")))
    other = _first_password(world, "microsoftStale", **login_body("MICROSOFT"))
    assert other.status_code == 400
    assert _row(world, "microsoftStale").passwordHash is None


def _wrong(code: str) -> str:
    return "000000" if code != "000000" else "111111"


@needs_db
def test_a_two_step_account_needs_the_code_after_the_proof(world, monkeypatch, keys):
    proof = _google(monkeypatch, world["address"]("twoStep"))
    missing = _first_password(world, "twoStep", **proof)
    assert missing.status_code == 400
    assert missing.headers.get("x-two-factor-required") == "1"
    wrong = _first_password(world, "twoStep", **proof, twoFactorCode=_wrong(two_factor.current_totp(SECRET)))
    assert wrong.status_code == 400
    assert wrong.json()["detail"] == two_factor.WRONG_CODE_DETAIL
    assert _row(world, "twoStep").passwordHash is None
    right = _first_password(world, "twoStep", **proof, twoFactorCode=two_factor.current_totp(SECRET))
    assert right.status_code == 200, right.text


@needs_db
def test_wrong_codes_here_spend_their_own_budget_and_never_lock_sign_in(world, monkeypatch):
    proof = _google(monkeypatch, world["address"]("budget"))
    wrong = _wrong(two_factor.current_totp(SECRET))
    statuses = [
        _first_password(world, "budget", **proof, twoFactorCode=wrong).status_code for _ in range(6)
    ]
    assert statuses == [400] * 5 + [429]
    row = _row(world, "budget")
    assert row.passwordHash is None
    assert (row.twoFactorFailedAttempts or 0) == 0, "the sign-in's code budget was spent"
    assert (row.twoFactorRecoveryFailedAttempts or 0) == 0
    assert not two_factor.is_locked(row) and not two_factor.fully_locked(row)
    locked_out = _first_password(world, "budget", **proof, twoFactorCode=two_factor.current_totp(SECRET))
    assert locked_out.status_code == 429


def test_boot_fails_without_a_key_when_values_were_sealed_under_one(keys, monkeypatch):
    monkeypatch.setattr(get_settings(), "two_factor_key_required", False)
    monkeypatch.setattr(two_factor, "encryption_census", _census(enabled=2, unreadable=2, versioned=2))
    with pytest.raises(RuntimeError, match="key was lost"):
        asyncio.run(two_factor.check_keys_at_boot())


def test_a_proof_issued_beyond_the_future_leeway_is_not_fresh():
    from app.api.routes import auth as auth_routes

    now = time.time()
    assert auth_routes._issued_recently(now + auth_routes.PROVIDER_PROOF_LEEWAY_SECONDS - 1, now)
    assert not auth_routes._issued_recently(now + auth_routes.PROVIDER_PROOF_LEEWAY_SECONDS + 5, now)
    assert not auth_routes._issued_recently(True, now), "a bool is not a timestamp"


@needs_db
def test_a_google_token_issued_in_the_future_is_refused(world, monkeypatch):
    early = _google(monkeypatch, world["address"]("mismatch"), age_seconds=-5 * 60)
    refused = _first_password(world, "mismatch", **early)
    assert refused.status_code == 400
    assert refused.headers.get("x-confirm-provider") == "GOOGLE"
    assert _row(world, "mismatch").passwordHash is None


@needs_db
def test_a_locked_sign_in_also_holds_the_first_password_door(world, monkeypatch):
    from datetime import timedelta

    from app.core.deps import invalidate_cached_user

    rate_limit.reset_account_credential_budget()
    person = world["people"]["locked"]
    _read(
        world["client"],
        db.user.update,
        where={"id": person.id},
        data={"twoFactorLockedUntil": datetime.now(UTC) + timedelta(minutes=10)},
    )
    invalidate_cached_user(person.id)
    proof = _google(monkeypatch, world["address"]("locked"))
    refused = _first_password(world, "locked", **proof, twoFactorCode=two_factor.current_totp(SECRET))
    assert refused.status_code == 429
    assert int(refused.headers["retry-after"]) > 60
    assert _row(world, "locked").passwordHash is None
    assert [rate_limit.first_password_code_attempt(person.id)[0] for _ in range(5)] == [True] * 5
    rate_limit.reset_account_credential_budget()
