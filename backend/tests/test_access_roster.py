import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.db import db
from app.core.security import create_access_token, hash_password
from app.main import app

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
    pytest.mark.anyio,
]

PASSWORD = "access-roster-filter-test-password"

ANCHOR = datetime(2024, 3, 1, tzinfo=UTC)

DATE_ROW_SPECS: tuple[tuple[str, str, int], ...] = (
    ("date-added", "createdAt", 1),
    ("date-requested", "requestedAt", 2),
    ("date-decided", "decidedAt", 3),
    ("date-joined", "joinedAt", 4),
    ("date-firstseen", "firstSeenAt", 5),
)
TIEBREAK_INSTANT = datetime(2023, 6, 15, 9, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
async def world():
    stamp = uuid.uuid4().hex[:8]

    def email(slug: str) -> str:
        group, sep, suffix = slug.partition("-")
        tail = f"-{suffix}" if sep else ""
        return f"rf-{group}-{stamp}{tail}@example.org".lower()

    rows: dict[str, Any] = {}
    tie_marker = f"tiebreak-marker-{stamp}"
    await db.connect()
    try:
        admin = await db.user.create(
            data={
                "email": email("admin"),
                "name": f"Roster Filter Admin {stamp}",
                "role": "ADMIN",
                "passwordHash": hash_password(PASSWORD),
            }
        )

        status_specs = (
            ("status-pending", "PENDING", None),
            ("status-active", "ACTIVE", "DESIGNER"),
            ("status-rejected", "REJECTED", "ADMIN"),
            ("status-suspended", "SUSPENDED", "RESEARCHER"),
        )
        for slug, row_status, admit_role in status_specs:
            rows[slug] = await db.accessroster.create(
                data={
                    "email": email(slug),
                    "status": row_status,
                    "admitRole": admit_role,
                }
            )

        for slug, column, offset in DATE_ROW_SPECS:
            rows[slug] = await db.accessroster.create(
                data={"email": email(slug), column: ANCHOR + timedelta(days=offset)}
            )

        for slug in ("tie-a", "tie-b"):
            rows[slug] = await db.accessroster.create(
                data={
                    "email": email(slug),
                    "createdAt": TIEBREAK_INSTANT,
                    "notes": tie_marker,
                }
            )
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "admin": admin,
            "rows": rows,
            "stamp": stamp,
            "email": email,
            "tie_marker": tie_marker,
        }


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=world['admin'].id)}"}


def _roster(client: Any, world: dict[str, Any], **params: Any) -> dict[str, Any]:
    response = client.get("/api/access/roster", params=params, headers=_headers(world))
    assert response.status_code == 200, response.text
    return response.json()


async def test_two_rows_sharing_a_sort_key_are_neither_repeated_nor_skipped_across_pages(
    world, client
):
    tie_ids = {world["rows"]["tie-a"].id, world["rows"]["tie-b"].id}

    def _page(number: int) -> dict[str, Any]:
        return _roster(client, world, search=world["tie_marker"], pageSize=1, page=number)

    first = _page(1)
    second = _page(2)
    assert first["total"] == 2
    assert second["total"] == 2
    assert len(first["items"]) == 1
    assert len(second["items"]) == 1
    assert {first["items"][0]["id"], second["items"][0]["id"]} == tie_ids

    repeat = _page(1)
    assert repeat["items"][0]["id"] == first["items"][0]["id"]
