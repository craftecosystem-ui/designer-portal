from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.core import security

SECRET = "compat-harness-not-a-secret-0123456789abcdef"
CENTURY_MINUTES = 100 * 365 * 24 * 60

JOSE_TOKENS = {
    "session": (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJjbWFiYzEyM2RlZjQ1NiIsImlhdCI6MTc5MTUwNDAwMC"
        "wiZXhwIjo0OTQ1MTA0MDAwLCJlbWFpbCI6ImRlc2lnbmVyQGV4YW1wbGUub3JnIiwicm9sZSI6IkRFU0lHTkVSIiwi"
        "Y3JlZCI6ImZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZmZm"
        "ZmZmZmYifQ.P0blwdoAVLdX21wQAAEIpfT0W32cfqOVOb89uC5t0TE"
    ),
    "dataset": (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJjbWFiYzEyM2RlZjQ1NiIsImlhdCI6MTc5MTUwNDAwMC"
        "wiZXhwIjo0OTQ1MTA0MDAwLCJzY29wZSI6ImRhdGFzZXQ6cmVhZCIsImVtYWlsIjoiZGVzaWduZXJAZXhhbXBsZS5v"
        "cmciLCJjcmVkIjoiZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZWVlZW"
        "VlZWVlZWVlZSJ9.8wPbxJ_y3RcXDT6kLae8ULGRzAzfP5fo4vhJ2V79XkQ"
    ),
    "legacy-no-cred": (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJjbWFiYzEyM2RlZjQ1NiIsImlhdCI6MTc5MTUwNDAwMC"
        "wiZXhwIjo0OTQ1MTA0MDAwfQ.DvyeRjYQkMRLVcadHGPYebt5OH3wFS5Hl_f0uIySUZY"
    ),
}

JOSE_CLAIMS = {
    "session": {
        "sub": "cmabc123def456",
        "iat": 1791504000,
        "exp": 4945104000,
        "email": "designer@example.org",
        "role": "DESIGNER",
        "cred": "f" * 64,
    },
    "dataset": {
        "sub": "cmabc123def456",
        "iat": 1791504000,
        "exp": 4945104000,
        "scope": "dataset:read",
        "email": "designer@example.org",
        "cred": "e" * 64,
    },
    "legacy-no-cred": {"sub": "cmabc123def456", "iat": 1791504000, "exp": 4945104000},
}


@pytest.fixture
def harness_secret(monkeypatch):
    settings = SimpleNamespace(
        jwt_secret=SECRET, jwt_algorithm="HS256", jwt_expires_minutes=CENTURY_MINUTES
    )
    monkeypatch.setattr(security, "get_settings", lambda: settings)


@pytest.mark.parametrize("kind", sorted(JOSE_TOKENS))
def test_a_token_jose_minted_decodes_to_the_same_claims(harness_secret, kind):
    claims = security.decode_access_token(JOSE_TOKENS[kind])
    assert claims == JOSE_CLAIMS[kind]
    assert list(claims) == list(JOSE_CLAIMS[kind])


@pytest.mark.parametrize(
    "token",
    [
        "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJzdWIiOiJhY2N0LTEiLCJpYXQiOjE3OTE1MDQwMDAsImV4cCI6NDk0NTEwNDAwMH0.",
        "not-a-token",
        "",
    ],
)
def test_what_jose_refused_is_refused(harness_secret, token):
    with pytest.raises(ValueError, match="Invalid or expired token"):
        security.decode_access_token(token)


def test_an_expired_token_is_refused(harness_secret):
    import jwt

    now = int(datetime.now(UTC).timestamp())
    expired = jwt.encode({"sub": "acct-1", "iat": now - 7200, "exp": now - 3600}, SECRET, algorithm="HS256")
    with pytest.raises(ValueError, match="Invalid or expired token"):
        security.decode_access_token(expired)
