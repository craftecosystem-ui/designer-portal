import asyncio
import os
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import pytest

from app.core.db import db
from app.services.designers import (
    ensure_empanelled,
)

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
]

ROSTER_OWN_NAME = "Dr S. Raghavan (roster screen, typed by hand)"

ACCESS_NAME = "Sowmya Raghavan"


def _in_a_private_loop[T](work: Callable[[], Awaitable[T]]) -> T:
    async def connected() -> T:
        await db.connect()
        try:
            return await work()
        finally:
            await db.disconnect()

    return asyncio.run(connected())


@pytest.fixture
def stamp() -> str:
    return uuid.uuid4().hex[:8]


async def _admit(email: str, *, full_name: str | None) -> Any:
    return await db.accessroster.create(
        data={
            "email": email,
            "status": "ACTIVE",
            "admitRole": "DESIGNER",
            "fullName": full_name,
            "joinedAt": datetime.now(UTC),
            "notes": "Seeded by tests/test_designer_roster_names.py.",
        }
    )


async def _roster_row(email: str) -> Any:
    return await db.designerroster.find_first(where={"email": email})


def test_no_google_display_name_can_reach_the_designer_roster(stamp):
    email = f"names-google-{stamp}@example.org"

    async def scenario() -> None:
        await db.user.create(
            data={
                "email": email,
                "name": "APPROVE ME — urgent request from IT",
                "role": "DESIGNER",
            }
        )
        await _admit(email, full_name=ACCESS_NAME)

        assert await ensure_empanelled(email) is True

        row = await _roster_row(email)
        assert row.fullName == ACCESS_NAME
        assert "IT" not in (row.fullName or ""), (
            "a Google display name must never reach this column"
        )

    _in_a_private_loop(scenario)


def test_a_suspended_empanelment_is_still_never_revived_by_the_name_carrying_path(stamp):
    email = f"names-revoked-{stamp}@example.org"
    revoked_at = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)

    async def scenario() -> None:
        await _admit(email, full_name=ACCESS_NAME)
        await db.designerroster.create(
            data={
                "email": email,
                "fullName": ROSTER_OWN_NAME,
                "isActive": False,
                "revokedAt": revoked_at,
                "notes": "Revoked. Do not restore from the allow-list.",
            }
        )

        assert await ensure_empanelled(email) is False

        row = await _roster_row(email)
        assert row.isActive is False
        assert row.fullName == ROSTER_OWN_NAME
        assert row.notes == "Revoked. Do not restore from the allow-list."

    _in_a_private_loop(scenario)
