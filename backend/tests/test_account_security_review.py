import asyncio
import functools
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import needs_db

from app.core.config import get_settings
from app.core.db import db
from app.core.deps import password_credential
from app.core.security import create_access_token, hash_password
from app.scale import rate_limit
from app.services import mailer, two_factor

PASSWORD = "security-review-original-1"
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def _scope(forwarded: str | None, peer: str = "127.0.0.1") -> dict[str, Any]:
    headers = [(b"x-forwarded-for", forwarded.encode("latin-1"))] if forwarded is not None else []
    return {"type": "http", "headers": headers, "client": (peer, 1234)}


@pytest.fixture
def hops(monkeypatch):
    def set_hops(value: int) -> None:
        monkeypatch.setattr(get_settings(), "forwarded_client_hops", value)

    return set_hops


def test_the_whole_process_has_a_forgot_password_cap(hops):
    hops(1)
    rate_limit.reset_account_credential_budget()
    try:
        cap = rate_limit.FORGOT_PASSWORD_GLOBAL_PER_MINUTE
        answers = [
            rate_limit.forgot_password_attempt(_scope(f"203.0.113.{i}"))[0] for i in range(cap + 1)
        ]
        assert answers == [True] * cap + [False]
    finally:
        rate_limit.reset_account_credential_budget()


ACCOUNTS: dict[str, tuple[str, bool, bool]] = {
    "admin": ("ADMIN", True, False),
    "changer": ("RESEARCHER", True, False),
    "googler": ("RESEARCHER", False, False),
    "googlerTwoStep": ("RESEARCHER", False, True),
    "temp": ("RESEARCHER", True, False),
    "linked": ("RESEARCHER", True, False),
    "selfBudget": ("RESEARCHER", True, False),
    "adminBudget": ("RESEARCHER", True, False),
    "masterA": ("MASTER_ADMIN", True, False),
    "masterB": ("MASTER_ADMIN", True, True),
    "enumLogin": ("RESEARCHER", True, False),
    "enumToken": ("ADMIN", True, False),
    "moved": ("RESEARCHER", True, False),
}


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]

    def address(slug: str) -> str:
        return f"secrev-{slug.lower()}-{stamp}@example.org"

    async def seed() -> dict[str, Any]:
        await db.connect()
        try:
            now = datetime.now(UTC)
            hashed = hash_password(PASSWORD)
            encrypted = two_factor.encrypt_secret(SECRET)
            people: dict[str, Any] = {}
            for slug, (role, has_password, two_step) in ACCOUNTS.items():
                data: dict[str, Any] = {
                    "email": address(slug),
                    "name": f"SecRev {slug}",
                    "role": role,
                    "passwordHash": hashed if has_password else None,
                    "passwordSetAt": now if has_password else None,
                    "authProvider": "LOCAL" if has_password else "GOOGLE",
                }
                if two_step:
                    data |= {
                        "twoFactorEnabled": True,
                        "twoFactorSecret": encrypted,
                        "twoFactorEnabledAt": now,
                    }
                people[slug] = await db.user.create(data=data)
                await db.accessroster.create(
                    data={
                        "email": address(slug),
                        "status": "ACTIVE",
                        "admitRole": role,
                        "joinedAt": now,
                        "notes": "Seeded by tests/test_account_security_review.py.",
                    }
                )
            return people
        finally:
            await db.disconnect()

    people = asyncio.run(seed())
    with TestClient(app) as client:
        yield {"client": client, "people": people, "address": address, "stamp": stamp}


@pytest.fixture
def mail_on(monkeypatch):
    monkeypatch.setattr(mailer, "mail_configured", lambda settings=None: True)


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _as(world: dict[str, Any], slug: str) -> dict[str, str]:
    person = world["people"][slug]
    return _bearer(create_access_token(subject=person.id, credential=password_credential(person)))


def _read(client: Any, call: Any, **kwargs: Any) -> Any:
    return client.portal.call(functools.partial(call, **kwargs))


def _fresh_google(monkeypatch: Any, email: str) -> dict[str, str]:
    from app.api.routes import auth as auth_routes

    claims = {"email": email, "email_verified": True, "iat": int(time.time())}
    monkeypatch.setattr(auth_routes, "verify_google_token", lambda _token: claims)
    return {"googleIdToken": "a-google-id-token"}


def _notices(client: Any, email: str) -> list[str]:
    rows = _read(client, db.emailmessage.find_many, where={"toAddress": email})
    return [row.kind for row in rows]


@needs_db
def test_a_password_change_ends_tokens_that_carry_no_fingerprint(world, mail_on):
    client = world["client"]
    person = world["people"]["changer"]
    legacy = create_access_token(subject=person.id)
    current = create_access_token(subject=person.id, credential=password_credential(person))
    assert client.get("/api/auth/me", headers=_bearer(legacy)).status_code == 200
    time.sleep(1.1)

    answer = client.post(
        "/api/auth/change-password",
        json={"currentPassword": PASSWORD, "newPassword": "security-review-new-1"},
        headers=_bearer(current),
    )
    assert answer.status_code == 200, answer.text
    fresh = answer.headers["x-session-token"]

    assert client.get("/api/auth/me", headers=_bearer(legacy)).status_code == 401
    assert client.get("/api/auth/me", headers=_bearer(current)).status_code == 401
    assert client.get("/api/auth/me", headers=_bearer(fresh)).status_code == 200
    row = _read(client, db.user.find_unique, where={"id": person.id})
    assert row.sessionsValidFrom is not None
    assert row.sessionsValidFrom.microsecond == 0
    assert mailer.PASSWORD_CHANGED in _notices(client, world["address"]("changer"))


@needs_db
def test_a_first_password_on_a_two_step_account_needs_the_code(world, mail_on, monkeypatch):
    client = world["client"]
    person = world["people"]["googlerTwoStep"]
    headers = _bearer(create_access_token(subject=person.id, credential=password_credential(person)))
    body = {
        "newPassword": "a-first-password-10",
        **_fresh_google(monkeypatch, world["address"]("googlerTwoStep")),
    }

    missing = client.post("/api/auth/change-password", json=body, headers=headers)
    assert missing.status_code == 400
    assert missing.headers.get("x-two-factor-required") == "1"
    current_code = two_factor.current_totp(SECRET)
    wrong = "000000" if current_code != "000000" else "111111"
    refused = client.post(
        "/api/auth/change-password", json={**body, "twoFactorCode": wrong}, headers=headers
    )
    assert refused.status_code == 400
    assert refused.headers.get("x-two-factor-required") == "1"
    assert refused.json()["detail"] == two_factor.WRONG_CODE_DETAIL
    row = _read(client, db.user.find_unique, where={"id": person.id})
    assert row.passwordHash is None, "nothing may be written before the second step is proved"

    accepted = client.post(
        "/api/auth/change-password",
        json={**body, "twoFactorCode": current_code},
        headers=headers,
    )
    assert accepted.status_code == 200, accepted.text
    assert mailer.PASSWORD_ADDED in _notices(client, world["address"]("googlerTwoStep"))


@needs_db
def test_nobody_changes_their_own_address(world):
    client = world["client"]
    admin = world["people"]["admin"]
    refused = client.patch(
        f"/api/users/{admin.id}",
        json={"email": f"moved-{world['stamp']}@example.org"},
        headers=_as(world, "admin"),
    )
    assert refused.status_code == 403
    assert refused.json()["detail"] == "Ask another administrator to change your email address."
    renamed = client.patch(
        f"/api/users/{admin.id}", json={"name": "SecRev admin renamed"}, headers=_as(world, "admin")
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["email"] == world["address"]("admin")


@needs_db
def test_a_master_admin_cannot_help_another_master_admin_back_in(world):
    client = world["client"]
    peer = world["people"]["masterB"]
    headers = _as(world, "masterA")
    attempts = [
        client.post(f"/api/users/{peer.id}/sign-out-everywhere", headers=headers),
        client.post("/api/auth/password-links", json={"userId": peer.id}, headers=headers),
        client.patch(f"/api/users/{peer.id}", json={"password": "peer-temporary-1"}, headers=headers),
        client.patch(f"/api/users/{peer.id}", json={"mustChangePassword": True}, headers=headers),
        client.delete(f"/api/users/{peer.id}/two-factor", headers=headers),
    ]
    assert [a.status_code for a in attempts] == [403] * len(attempts), [a.text for a in attempts]
    row = _read(client, db.user.find_unique, where={"id": peer.id})
    assert row.twoFactorEnabled is True and row.sessionsValidFrom is None


def _eleven(client: Any, path: str, email: str) -> list[tuple[int, Any]]:
    answers = []
    for n in range(11):
        reply = client.post(path, json={"email": email, "password": f"a-wrong-guess-{n}"})
        answers.append((reply.status_code, reply.json()))
    return answers


@needs_db
@pytest.mark.parametrize(("path", "slug"), [("/api/auth/login", "enumLogin"), ("/api/datasets/token", "enumToken")])
def test_an_unknown_address_answers_exactly_as_a_real_one_does(world, path, slug):
    client = world["client"]
    rate_limit.reset_account_credential_budget()
    known = _eleven(client, path, world["address"](slug))
    unknown = _eleven(client, path, f"nobody-{slug.lower()}-{world['stamp']}@example.org")
    assert known == unknown
    assert [code for code, _ in known] == [401] * 10 + [429]
    respelled = client.post(
        path,
        json={"email": f"  NoBody-{slug}-{world['stamp']}@Example.org ", "password": "another-guess"},
    )
    assert respelled.status_code == 429


def test_an_unknown_identifier_spends_a_bcrypt_check_like_a_real_one(monkeypatch):
    from app.core import security

    checked: list[bytes] = []
    real = security.bcrypt.checkpw
    monkeypatch.setattr(security.bcrypt, "checkpw", lambda pw, hashed: checked.append(hashed) or real(pw, hashed))
    assert security.verify_password_or_decoy("a-wrong-guess", None) is False
    assert checked == [security._TIMING_DECOY_HASH.encode("ascii")]


def test_one_identifier_typed_two_ways_is_one_key():
    from app.services.identity import identifier_key

    assert identifier_key("  Someone@Example.ORG ") == identifier_key("someone@example.org")
    assert identifier_key("someone@example.org") != identifier_key("other@example.org")


@needs_db
def test_a_password_set_with_a_new_address_tells_the_old_address_too(world, mail_on):
    client = world["client"]
    person = world["people"]["moved"]
    old_address = world["address"]("moved")
    new_address = f"secrev-moved-new-{world['stamp']}@example.org"
    answer = client.patch(
        f"/api/users/{person.id}",
        json={"email": new_address, "password": "a-temporary-one-2"},
        headers=_as(world, "admin"),
    )
    assert answer.status_code == 200, answer.text
    assert _notices(client, old_address).count(mailer.PASSWORD_CHANGED) == 1
    assert _notices(client, new_address).count(mailer.PASSWORD_CHANGED) == 1
    again = client.patch(
        f"/api/users/{person.id}", json={"password": "a-temporary-one-3"}, headers=_as(world, "admin")
    )
    assert again.status_code == 200, again.text
    assert _notices(client, old_address).count(mailer.PASSWORD_CHANGED) == 1
    assert _notices(client, new_address).count(mailer.PASSWORD_CHANGED) == 2
