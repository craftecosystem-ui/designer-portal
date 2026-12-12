import os
import uuid
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from app.services.app_settings import (
    DEFAULT_TIMEZONE,
    is_valid_timezone,
)


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _host_has_tz_database() -> bool:
    try:
        ZoneInfo(DEFAULT_TIMEZONE)
    except Exception:  # noqa: BLE001
        return False
    return True


HAS_TZDATA = _host_has_tz_database()


@pytest.mark.parametrize(
    "typed",
    [
        "IST",
        "",
        "../../etc/passwd",
    ],
)
def test_a_string_the_queue_cannot_use_is_refused(typed: str) -> None:
    if HAS_TZDATA and _resolvable(typed):
        pytest.skip(f"{typed!r} is a real zone on this host, so it is legitimately accepted")
    assert is_valid_timezone(typed) is False


def _resolvable(name: str) -> bool:
    try:
        ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return False
    return True


_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

route = pytest.mark.skipif(
    not _LOCAL, reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL"
)


@pytest.fixture(scope="module")
async def hub():
    from fastapi.testclient import TestClient

    from app.core.db import db
    from app.core.security import hash_password
    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        admin = await db.user.create(data={
            "email": f"settings-tz-{stamp}@example.org",
            "name": "Settings Master Admin",
            "role": "MASTER_ADMIN",
            "passwordHash": hash_password("batch-timezone-test-password"),
        })
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {"client": client, "admin": admin}


def _auth(hub: dict[str, Any]) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(subject=hub['admin'].id)}"}


@route
@pytest.mark.anyio
async def test_an_unusable_timezone_is_refused_and_nothing_is_written(hub) -> None:
    client = hub["client"]
    before = client.get("/api/settings", headers=_auth(hub))
    assert before.status_code == 200, before.text
    stored = before.json()["batchTimezone"]

    refused = client.put("/api/settings", json={"batchTimezone": "IST"}, headers=_auth(hub))

    assert refused.status_code == 422, refused.text
    detail = refused.json()["detail"]
    assert "'IST'" in detail and "time zone" in detail, "the answer must name the bad value"
    after = client.get("/api/settings", headers=_auth(hub))
    assert after.json()["batchTimezone"] == stored
