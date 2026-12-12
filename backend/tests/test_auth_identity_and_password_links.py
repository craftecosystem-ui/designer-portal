import base64
import io
import json
import logging
from datetime import UTC, datetime, timedelta

import pytest

from app.services import credential_links, identity


def test_normalisation_matches_the_migrations_sql():
    assert identity.normalise_phone("+91 (98765) 43210") == "9876543210"
    assert identity.normalise_empanelment_no("emp/2026/0042") == "EMP20260042"


@pytest.fixture(autouse=True)
def _signing_secret(monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(
        settings, "jwt_secret", "test-secret-that-is-long-enough-for-hs256-x", raising=False
    )
    yield


def _mint(**overrides):
    args = {
        "user_id": "usr_1234567890",
        "purpose": credential_links.RESET,
        "expires_at": datetime.now(UTC) + timedelta(hours=2),
        "password_hash": "$2b$12$abcdefghijklmnopqrstuv",
    }
    args.update(overrides)
    return credential_links.mint_token(**args)


def test_a_tampered_body_is_refused_as_malformed():
    token = _mint()
    body, signature = token.split(".", 1)
    decoded = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    decoded["sub"] = "somebody-else"
    forged = base64.urlsafe_b64encode(json.dumps(decoded).encode()).decode().rstrip("=")
    assert credential_links.verify_token(f"{forged}.{signature}").reason == credential_links.MALFORMED


def test_an_expired_token_says_so_rather_than_malformed():
    token = _mint(expires_at=datetime.now(UTC) - timedelta(minutes=1))
    assert credential_links.verify_token(token).reason == credential_links.EXPIRED


def test_a_token_longer_than_the_cap_is_refused_before_any_hmac():
    assert (
        credential_links.verify_token("x" * (credential_links.MAX_TOKEN_LENGTH + 1)).reason
        == credential_links.MALFORMED
    )


def test_the_fingerprint_changes_when_the_password_changes():
    before = credential_links.credential_fingerprint("$2b$12$one")
    after = credential_links.credential_fingerprint("$2b$12$two")
    assert before != after
    assert credential_links.fingerprint_matches("$2b$12$one", before)
    assert not credential_links.fingerprint_matches("$2b$12$two", before)


def test_a_token_with_no_nonce_is_refused():
    body = base64.urlsafe_b64encode(
        json.dumps(
            {
                "v": 1,
                "sub": "usr_1234567890",
                "purpose": credential_links.RESET,
                "exp": int((datetime.now(UTC) + timedelta(hours=2)).timestamp()),
                "cred": credential_links.credential_fingerprint("$2b$12$abcdefghijklmnopqrstuv"),
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
    ).decode().rstrip("=")
    token = f"{body}.{credential_links._sign(body)}"  # noqa: SLF001 - forging one on purpose
    assert credential_links.verify_token(token).reason == credential_links.MALFORMED

def test_the_stored_digest_is_not_the_token():
    token = _mint()
    digest = credential_links.token_digest(token)
    assert token not in digest
    assert len(digest) == 64


def test_the_account_budget_closes_after_enough_failures():
    from app.scale.rate_limit import account_credential_attempt, reset_account_credential_budget

    reset_account_credential_budget()
    outcomes = [account_credential_attempt("acct-guessed")[0] for _ in range(40)]
    assert outcomes[0] is True
    assert outcomes[-1] is False


def test_one_account_is_one_bucket_however_it_was_addressed():
    from app.scale.rate_limit import account_credential_attempt, reset_account_credential_budget

    reset_account_credential_budget()
    while account_credential_attempt("acct-a")[0]:
        pass
    assert account_credential_attempt("acct-b")[0] is True


def _account(**fields):
    from types import SimpleNamespace

    base = {
        "id": "acct-target",
        "email": "target@example.org",
        "role": "RESEARCHER",
        "passwordHash": "$2b$12$abcdefghijklmnopqrstuv",
        "firstLoginAt": datetime.now(UTC),
    }
    base.update(fields)
    return SimpleNamespace(**base)


def _actor(role: str, user_id: str = "acct-actor"):
    return _account(id=user_id, email=f"{user_id}@example.org", role=role)


def test_nobody_may_reset_their_own_credentials_through_a_provisioning_door():
    from fastapi import HTTPException

    from app.services.account_provisioning import (
        OWN_CREDENTIALS_DETAIL,
        assert_may_reset_credentials,
    )

    for role in ("MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"):
        actor = _actor(role)
        with pytest.raises(HTTPException) as refused:
            assert_may_reset_credentials(actor, actor)
        assert refused.value.status_code == 403
        assert refused.value.detail == OWN_CREDENTIALS_DETAIL


@pytest.mark.parametrize(
    ("actor_role", "target_role", "allowed"),
    [
        ("ADMIN", "MASTER_ADMIN", False),
        ("ADMIN", "ADMIN", False),
        ("MASTER_ADMIN", "MASTER_ADMIN", False),
        ("MASTER_ADMIN", "ADMIN", True),
        ("MINISTRY_ADMIN", "ADMIN", False),
        ("MINISTRY_ADMIN", "MINISTRY_ADMIN", False),
        ("MINISTRY_ADMIN", "REGIONAL_DIRECTOR", True),
        ("MINISTRY_ADMIN", "DESIGNER", True),
        ("REGIONAL_DIRECTOR", "DESIGNER", False),
        ("ASSISTANT_DIRECTOR", "DESIGNER", False),
        ("PROFESSOR", "RESEARCHER", False),
    ],
)
def test_a_password_link_is_authorised_on_the_target(actor_role, target_role, allowed):
    from fastapi import HTTPException

    from app.services.account_provisioning import assert_may_reset_credentials

    target = _account(id="acct-other", role=target_role)
    if allowed:
        assert_may_reset_credentials(_actor(actor_role), target)
        return
    with pytest.raises(HTTPException) as refused:
        assert_may_reset_credentials(_actor(actor_role), target)
    assert refused.value.status_code == 403


@pytest.mark.parametrize(
    ("issuer_role", "target_role", "still"),
    [
        (None, "ADMIN", True),
        ("MASTER_ADMIN", "MASTER_ADMIN", True),
        ("MINISTRY_ADMIN", "RESEARCHER", True),
        ("MINISTRY_ADMIN", "MINISTRY_ADMIN", False),
        ("MINISTRY_ADMIN", "ADMIN", False),
        ("ADMIN", "MASTER_ADMIN", False),
        ("ASSISTANT_DIRECTOR", "DESIGNER", True),
        ("ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", False),
    ],
)
def test_a_link_is_redeemable_while_its_issuer_could_still_manage_the_account(
    issuer_role, target_role, still
):
    from app.services.account_provisioning import issuer_still_manages

    issuer = None if issuer_role is None else _actor(issuer_role)
    assert issuer_still_manages(issuer, _account(id="acct-other", role=target_role)) is still


async def test_the_access_approval_never_writes_an_existing_account(monkeypatch):
    from types import SimpleNamespace

    from app.api.routes import access as access_routes
    from app.services import signin_role

    account = _account(role="RESEARCHER")
    written: list[dict] = []

    class _Users:
        async def find_unique(self, where):
            return account if where == {"email": account.email} else None

        async def update(self, where, data):
            written.append(data)
            return account

    async def _revoke(_user_id):
        raise AssertionError("an approval withdrew a password link")

    monkeypatch.setattr(access_routes, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(access_routes, "credential_links", SimpleNamespace(revoke_outstanding=_revoke), raising=False)
    said = await access_routes._role_kept(account.email, "PROFESSOR")  # noqa: SLF001
    assert written == []
    assert said == signin_role.role_kept_sentence(account.email, "RESEARCHER", "PROFESSOR")
    assert "Manage users" in said


def test_the_master_admins_mailbox_is_every_spelling_of_it_and_its_account_only_one(monkeypatch):
    from app.core.config import get_settings
    from app.services.account_provisioning import is_master_address, is_master_email

    monkeypatch.setattr(get_settings(), "master_admin_email", "New.Master@gmail.com")
    for spelling in (
        "new.master@gmail.com",
        "newmaster@gmail.com",
        "newmaster+handover@googlemail.com",
        "NEW.MASTER@GMAIL.COM",
    ):
        assert is_master_email(spelling), spelling
    assert not is_master_email("new.master2@gmail.com")
    assert is_master_address("new.master@gmail.com")
    assert is_master_address(" NEW.MASTER@gmail.com ")
    assert not is_master_address("newmaster@gmail.com")

    monkeypatch.setattr(get_settings(), "master_admin_email", "")
    assert not is_master_email("")
    assert not is_master_email("anybody@gmail.com")
    assert not is_master_address("")


def test_only_an_admin_may_move_a_capability_flag():
    from fastapi import HTTPException

    from app.services.account_provisioning import assert_may_grant

    ministry = _actor("MINISTRY_ADMIN")
    with pytest.raises(HTTPException) as refused:
        assert_may_grant(ministry, {"canReview": True})
    assert refused.value.status_code == 403
    assert_may_grant(ministry, {"canReview": False, "canDownloadDataset": False})
    held = _account(canReview=True)
    assert_may_grant(ministry, {"canReview": True}, current=held)
    with pytest.raises(HTTPException):
        assert_may_grant(ministry, {"canReview": False}, current=held)
    assert_may_grant(_actor("ADMIN"), {"canReview": True, "canDownloadDataset": True})


def test_every_password_field_shares_one_ceiling():
    from pydantic import ValidationError

    from app.core.security import MAX_PASSWORD_LENGTH
    from app.schemas.auth import ChangePasswordRequest, SetPasswordRequest
    from app.schemas.users import UserCreate, UserUpdate

    assert MAX_PASSWORD_LENGTH == 200
    at_limit = "p" * MAX_PASSWORD_LENGTH
    over = "p" * (MAX_PASSWORD_LENGTH + 1)
    body = {"email": "a@example.org", "name": "A"}
    assert UserCreate(**body, password=at_limit).password == at_limit
    assert UserUpdate(password=at_limit).password == at_limit
    assert ChangePasswordRequest(currentPassword=at_limit, newPassword=at_limit)
    assert SetPasswordRequest(token="t", password=at_limit)
    for build in (
        lambda: UserCreate(**body, password=over),
        lambda: UserUpdate(password=over),
        lambda: ChangePasswordRequest(currentPassword=over, newPassword="long-enough"),
        lambda: ChangePasswordRequest(currentPassword="x", newPassword=over),
        lambda: SetPasswordRequest(token="t", password=over),
    ):
        with pytest.raises(ValidationError):
            build()


def test_the_password_is_kept_exactly_as_typed_and_the_flag_defaults_on():
    from app.schemas.users import UserCreate, UserUpdate

    created = UserCreate(email="a@example.org", name="A", password="  spaced out  ")
    assert created.password == "  spaced out  ", "a password must never be trimmed"
    assert created.mustChangePassword is True
    assert UserUpdate().mustChangePassword is None


async def test_two_password_accounts_on_one_mailbox_refuse_the_google_sign_in(monkeypatch):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.api.routes import auth as auth_routes

    async def _two(_email):
        return [
            SimpleNamespace(id="a", authProvider="LOCAL"),
            SimpleNamespace(id="b", authProvider="LOCAL"),
        ]

    monkeypatch.setattr(auth_routes.access_roster, "accounts_on_the_mailbox_for_sign_in", _two)
    with pytest.raises(HTTPException) as refused:
        await auth_routes._local_account_on_the_mailbox("someone@gmail.com")  # noqa: SLF001
    assert refused.value.status_code == 409
    assert refused.value.detail == auth_routes.GOOGLE_AMBIGUOUS_ACCOUNT_DETAIL


@pytest.mark.parametrize(
    ("role", "password_hash", "promoted"),
    [
        ("DESIGNER", "$2b$12$somebody.elses.password.hash", False),
        ("ADMIN", "$2b$12$somebody.elses.password.hash", False),
        ("MASTER_ADMIN", "$2b$12$the.masters.own.password.hash", True),
        ("RESEARCHER", None, True),
    ],
)
async def test_the_masters_google_sign_in_promotes_no_account_somebody_else_holds_a_password_to(
    monkeypatch, caplog, role, password_hash, promoted
):
    import logging
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.api.routes import auth as auth_routes
    from app.core.config import get_settings

    master = "the.master@example.org"
    monkeypatch.setattr(get_settings(), "master_admin_email", master)
    monkeypatch.setattr(
        auth_routes,
        "verify_google_token",
        lambda _token: {"email": master, "email_verified": True, "name": "The Master"},
    )

    async def _admits(email, *, is_master):
        assert is_master, "the configured master was gated by the allow-list"

    async def _not_rostered(_email):
        return False

    monkeypatch.setattr(auth_routes, "assert_access_admits", _admits)
    monkeypatch.setattr(auth_routes, "roster_allows", _not_rostered)
    monkeypatch.setattr(auth_routes, "invalidate_cached_user", lambda _user_id: None)

    planted = SimpleNamespace(
        id="acct-at-the-masters-address",
        email=master,
        role=role,
        passwordHash=password_hash,
        authProvider="LOCAL" if password_hash else "GOOGLE",
    )
    writes: list[dict] = []

    class _Users:
        async def find_unique(self, where):
            return planted if where == {"email": master} else None

        async def update(self, where, data):
            assert where == {"id": planted.id}
            writes.append(data)
            return SimpleNamespace(**{**vars(planted), **data})

        async def create(self, data):
            raise AssertionError("the master's sign-in created a second account beside the first")

    monkeypatch.setattr(auth_routes, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(auth_routes, "roster_barred", _never_barred)

    if promoted:
        user, _access = await auth_routes.login_with_google("stand-in-for-a-real-token")
        assert [data.get("role") for data in writes] == ["MASTER_ADMIN"]
        assert user.role == "MASTER_ADMIN"
        return
    with (
        caplog.at_level(logging.ERROR, logger=auth_routes.logger.name),
        pytest.raises(HTTPException) as refused,
    ):
        await auth_routes.login_with_google("stand-in-for-a-real-token")
    assert refused.value.status_code == 409
    assert refused.value.detail == auth_routes.MASTER_ADDRESS_HOLDS_A_PASSWORD_ACCOUNT_DETAIL
    assert "scripts/seed_admin.py" not in refused.value.detail
    assert "administrator" in refused.value.detail
    assert writes == [], "the refused account was written to anyway"
    logged = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert logged and "scripts/seed_admin.py" in logged[-1].getMessage()
    assert planted.id in logged[-1].getMessage()
    assert "somebody.elses" not in logged[-1].getMessage(), "a password hash reached the log"


def _roster_row(email: str, status: str, **columns):
    from types import SimpleNamespace

    blank = dict.fromkeys(("admitRole", "fullName", "notes", "decidedAt", "decidedById"))
    return SimpleNamespace(id=f"row-{email}", email=email, status=status, **{**blank, **columns})


async def _follow(monkeypatch, rows, *, racing=None):
    from types import SimpleNamespace

    from prisma.errors import UniqueViolationError

    from app.services import access_roster

    answers = dict(rows)
    created: list[dict] = []
    updated: list[tuple[str, dict]] = []

    async def _access_row(email):
        return answers.get(access_roster.canonical_email(email))

    async def _carry(*_args, **_kwargs):
        return False

    class _Rows:
        async def create(self, data):
            if racing is not None:
                answers[racing.email] = racing
                raise UniqueViolationError({"user_facing_error": {"message": "email taken"}})
            created.append(data)
            return SimpleNamespace(id="row-created", **data)

        async def update(self, where, data):
            updated.append((where["id"], data))
            return SimpleNamespace(id=where["id"], **data)

    monkeypatch.setattr(access_roster, "access_row", _access_row)
    monkeypatch.setattr(access_roster, "carry_ended_empanelment", _carry)
    monkeypatch.setattr(access_roster, "db", SimpleNamespace(accessroster=_Rows()))
    moved = await access_roster.follow_email_change(
        "barred.person@gmail.com", "fresh@example.org", actor_id="acct-mover"
    )
    return moved, created, updated


async def test_a_barred_row_is_created_at_a_fresh_mailbox_and_the_old_one_stays_barred(monkeypatch):
    from datetime import UTC, datetime

    from app.services import access_roster

    decided = datetime(2026, 9, 1, tzinfo=UTC)
    old = _roster_row(
        "barredperson@gmail.com",
        "SUSPENDED",
        admitRole="RESEARCHER",
        fullName="Barred Person",
        decidedAt=decided,
        decidedById="acct-the-admin-who-barred",
        notes="Suspended after the audit.",
    )
    moved, created, updated = await _follow(monkeypatch, {"barredperson@gmail.com": old})
    assert moved == access_roster.EmailMove("SUSPENDED", False)
    assert updated == [], "the barred row was moved off the old mailbox"
    assert created == [
        {
            "email": "fresh@example.org",
            "status": "SUSPENDED",
            "decidedAt": decided,
            "decidedById": "acct-the-admin-who-barred",
            "admitRole": "RESEARCHER",
            "fullName": "Barred Person",
            "notes": access_roster.BAR_CARRIED_BY_EMAIL_MOVE_NOTE,
        }
    ]


async def test_one_account_per_mailbox_is_asked_of_gmail_alone_and_never_of_the_account_moving(
    monkeypatch,
):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.services import account_provisioning as provisioning

    literal: list[dict] = []
    folded: list[str] = []
    on_the_mailbox: dict[str, list | None] = {
        "aperson@gmail.com": [SimpleNamespace(id="acct-owner")],
        "cut@gmail.com": None,
    }

    class _Users:
        async def find_first(self, where):
            literal.append(where)

    async def _fold(email):
        folded.append(email)
        return on_the_mailbox.get(provisioning.canonical_email(email), [])

    monkeypatch.setattr(provisioning, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(provisioning.access_roster, "accounts_on_the_mailbox_for_sign_in", _fold)

    assert await provisioning.email_in_use("a.person+x@gmail.com") is True
    assert await provisioning.email_in_use("APerson@googlemail.com", except_id="acct-mover") is True
    assert await provisioning.email_in_use("a.person@gmail.com", except_id="acct-owner") is False
    assert await provisioning.email_in_use("a.person@example.org") is False
    assert folded == ["a.person+x@gmail.com", "APerson@googlemail.com", "a.person@gmail.com"], (
        "a non-Gmail address was swept, or a Gmail one was not"
    )
    assert len(literal) == 4, "the literal question stopped being asked first"
    with pytest.raises(HTTPException) as cut:
        await provisioning.email_in_use("cut@gmail.com")
    assert cut.value.status_code == 503
    assert cut.value.detail == provisioning.MAILBOX_UNCHECKED_DETAIL


@pytest.mark.parametrize(
    ("actor_role", "role", "refused"),
    [
        ("MINISTRY_ADMIN", "PROFESSOR", True),
        ("MINISTRY_ADMIN", "RESEARCHER", True),
        ("ADMIN", "PROFESSOR", False),
        ("MASTER_ADMIN", "RESEARCHER", False),
    ],
)
async def test_only_an_admin_carries_an_ended_empanelment_onto_an_active_one(
    monkeypatch, actor_role, role, refused
):
    from fastapi import HTTPException

    from app.services import account_provisioning as provisioning

    async def _not_barred(_email):
        return None

    async def _ended(email):
        return email == "ended@example.org"

    async def _active(email):
        return email == "empanelled@example.org"

    monkeypatch.setattr(provisioning, "barred_status", _not_barred)
    monkeypatch.setattr(provisioning, "empanelment_suspended", _ended)
    monkeypatch.setattr(provisioning, "empanelment_active", _active)
    actor = _actor(actor_role)

    async def move(new_email):
        return await provisioning.assert_not_escaping_a_bar(
            actor, "ended@example.org", new_email, role=role
        )

    assert await move("nobody@example.org") == (None, False)
    if not refused:
        assert await move("empanelled@example.org") == (None, False)
        return
    with pytest.raises(HTTPException) as stopped:
        await move("empanelled@example.org")
    assert stopped.value.status_code == 409
    assert stopped.value.detail == provisioning.ENDING_AN_EMPANELMENT_BY_MOVING_DETAIL.format(
        email="ended@example.org", destination="empanelled@example.org"
    )


LINK_TOKEN = "eyJzdWIiOiJhY2N0LTA0NTEifQ.Link-Token-Signature-0451"


def _uvicorn_access_record(path: str, query: bytes) -> logging.LogRecord:
    from uvicorn.protocols.utils import get_client_addr, get_path_with_query_string

    scope = {
        "client": ("203.0.113.7", 51234),
        "method": "GET",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": query,
        "http_version": "1.1",
    }
    arguments = (
        get_client_addr(scope),
        scope["method"],
        get_path_with_query_string(scope),
        scope["http_version"],
        200,
    )
    return logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 0, '%s - "%s %s HTTP/%s" %d', arguments, None
    )


def _access_formatter() -> logging.Formatter:
    from uvicorn.config import LOGGING_CONFIG
    from uvicorn.logging import AccessFormatter

    return AccessFormatter(LOGGING_CONFIG["formatters"]["access"]["fmt"], use_colors=False)


def test_the_access_line_for_a_link_check_never_carries_the_token():
    from app.main import AccessLogRedaction

    record = _uvicorn_access_record("/api/auth/set-password", f"token={LINK_TOKEN}".encode())
    assert AccessLogRedaction().filter(record) is True
    line = _access_formatter().format(record)
    assert LINK_TOKEN not in line
    assert line.endswith(
        '203.0.113.7:51234 - "GET /api/auth/set-password?token=[redacted] HTTP/1.1" 200 OK'
    )


@pytest.mark.parametrize(
    ("path", "query", "logged"),
    [
        ("/api/auth/set-password", b"Token=abc", "/api/auth/set-password?Token=[redacted]"),
        (
            "/api/x",
            b"page=2&access_token=a&ID_TOKEN=b&refresh_token=c&code=d&key=e&Password=f&secret=g",
            "/api/x?page=2&access_token=[redacted]&ID_TOKEN=[redacted]&refresh_token=[redacted]"
            "&code=[redacted]&key=[redacted]&Password=[redacted]&secret=[redacted]",
        ),
        ("/api/auth/set-password", b"%74oken=abc", "/api/auth/set-password?%74oken=[redacted]"),
        (
            "/api/artisans",
            b"pageKey=7&tokenCount=3&monkey=1",
            "/api/artisans?pageKey=7&tokenCount=3&monkey=1",
        ),
        ("/api/auth/set-password", b"token=&token", "/api/auth/set-password?token=&token"),
        ("/api/artisans", b"page=2&pageSize=50", "/api/artisans?page=2&pageSize=50"),
        ("/api/auth/set-password", b"", "/api/auth/set-password"),
    ],
)
def test_only_a_credentials_value_leaves_the_access_line(path, query, logged):
    from app.main import AccessLogRedaction

    record = _uvicorn_access_record(path, query)
    client, method, _path, http_version, status_code = record.args
    AccessLogRedaction().filter(record)
    assert record.args == (client, method, logged, http_version, status_code)


def test_the_filter_never_raises_over_a_line_it_cannot_read(monkeypatch):
    import app.main

    def _unreadable(_path):
        raise RuntimeError("a path the filter cannot read")

    monkeypatch.setattr(app.main, "redact_query_credentials", _unreadable)
    record = _uvicorn_access_record("/api/auth/set-password", b"token=abc")
    arguments = record.args
    assert app.main.AccessLogRedaction().filter(record) is True
    assert record.args is arguments


def test_importing_the_application_puts_the_filter_on_uvicorns_access_logger():
    import app.main

    access = logging.getLogger("uvicorn.access")
    assert any(isinstance(each, app.main.AccessLogRedaction) for each in access.filters)

    written = io.StringIO()
    handler = logging.StreamHandler(written)
    handler.setFormatter(_access_formatter())
    level = access.level
    access.addHandler(handler)
    access.setLevel(logging.INFO)
    try:
        access.info(
            '%s - "%s %s HTTP/%s" %d',
            "203.0.113.7:51234",
            "GET",
            f"/api/auth/set-password?token={LINK_TOKEN}",
            "1.1",
            200,
        )
    finally:
        access.removeHandler(handler)
        access.setLevel(level)
    assert LINK_TOKEN not in written.getvalue()
    assert '"GET /api/auth/set-password?token=[redacted] HTTP/1.1" 200 OK' in written.getvalue()


def test_a_refused_google_credential_is_never_written_to_the_log(monkeypatch, caplog):
    from types import SimpleNamespace

    from fastapi import HTTPException
    from google.auth import jwt as google_jwt

    from app.api.routes import auth as auth_routes

    pasted = "Pasted-Into-The-Google-Field-0451"
    monkeypatch.setattr(
        auth_routes,
        "get_settings",
        lambda: SimpleNamespace(google_client_ids=["web-client", "android-client"]),
    )
    monkeypatch.setattr(
        auth_routes.google_id_token,
        "verify_oauth2_token",
        lambda token, _request, _audience: google_jwt.decode_header(token),
    )
    with (
        caplog.at_level(logging.INFO, logger=auth_routes.logger.name),
        pytest.raises(HTTPException) as refused,
    ):
        auth_routes.verify_google_token(pasted)
    assert refused.value.status_code == 401
    assert pasted not in caplog.text
    assert [
        record.getMessage() for record in caplog.records if record.name == auth_routes.logger.name
    ] == [
        f"Google token rejected for configured audience {audience}: it did not verify "
        "(MalformedError)"
        for audience in ("web-client", "android-client")
    ]


TYPED = "Typed-On-The-Command-Line-0451"


def _provision_argv(*extra: str, role: str = "RESEARCHER") -> list[str]:
    return [
        "--email", "person@example.org", "--name", "A Person", "--role", role,
        "--actor-email", "admin@example.org", *extra,
    ]


@pytest.mark.parametrize(
    "argv",
    [
        _provision_argv(f"--a={TYPED}"),
        _provision_argv(role=TYPED),
        _provision_argv(f"--apply={TYPED}"),
        _provision_argv("--password", TYPED),
    ],
)
async def test_the_provisioning_script_never_repeats_what_was_typed(argv):
    from scripts import provision_account

    out, err = io.StringIO(), io.StringIO()
    code = await provision_account.run(argv, environ={}, out=out, err=err)
    assert code == provision_account.EXIT_USAGE
    assert TYPED not in out.getvalue() + err.getvalue()
    assert err.getvalue().endswith(f"error: {provision_account.UNREADABLE_ARGUMENTS}\n")


def _link_check_client():
    import httpx

    from app.main import create_app

    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://link-check.test"
    )


@pytest.mark.parametrize(
    "token",
    [
        "",
        "a.b.c",
        "x" * (credential_links.MAX_TOKEN_LENGTH + 1),
    ],
    ids=["empty", "two-separators", "over-long"],
)
async def test_both_doors_give_one_answer_over_http(token):
    async with _link_check_client() as client:
        by_query = await client.get("/api/auth/set-password", params={"token": token})
        by_body = await client.post("/api/auth/set-password/check", json={"token": token})
    assert by_query.status_code == by_body.status_code == 200
    assert by_body.json() == by_query.json()
    assert by_body.json()["valid"] is False
    assert by_body.json()["reason"] in {credential_links.MISSING, credential_links.MALFORMED}


def test_the_rate_limiter_treats_both_doors_alike():
    from app.scale import rate_limit

    for path in ("/api/auth/set-password", "/api/auth/set-password/check"):
        assert not path.startswith(rate_limit._EXEMPT_PREFIXES), path
        assert not path.startswith(rate_limit._CREDENTIAL_PREFIXES), path


async def test_neither_door_writes_the_token_to_a_log(monkeypatch, caplog):
    from types import SimpleNamespace

    from app.api.routes import auth as auth_routes
    from app.schemas.auth import PasswordLinkCheckRequest

    rows = {
        "acct-target": _account(id="acct-target", role="ADMIN"),
        "acct-issuer": _actor("MINISTRY_ADMIN", user_id="acct-issuer"),
    }

    async def _describe(_raw):
        return credential_links.TokenVerdict(
            True, None, "acct-target", credential_links.INVITE, "acct-issuer"
        )

    class _Users:
        async def find_unique(self, where):
            return rows.get(where["id"])

    monkeypatch.setattr(auth_routes.credential_links, "describe_token", _describe)
    monkeypatch.setattr(auth_routes, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(auth_routes, "roster_barred", _never_barred)
    with (
        caplog.at_level(logging.DEBUG),
        caplog.at_level(logging.DEBUG, logger=auth_routes.logger.name),
    ):
        by_query = await auth_routes.check_set_password_token(token=LINK_TOKEN)
        by_body = await auth_routes.check_set_password_token_in_body(
            PasswordLinkCheckRequest(token=LINK_TOKEN)
        )
    assert by_body == by_query == {
        "valid": False,
        "reason": credential_links.REVOKED,
        "purpose": None,
    }
    refusals = [r for r in caplog.records if "refused password link" in r.getMessage()]
    assert len(refusals) == 2, "the line under test was not written"
    assert all("acct-target" in r.getMessage() for r in refusals)
    assert LINK_TOKEN not in caplog.text


async def _never_barred(_user):
    return False
