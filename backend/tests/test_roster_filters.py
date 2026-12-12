import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.db import db
from app.core.security import create_access_token

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
    pytest.mark.anyio,
]

ROSTER = "/api/designers/roster"
INSTITUTIONS = "/api/designers/roster/institutions"


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    tie_tag = f"Roster Filters Tie {stamp}"

    def email(slug: str) -> str:
        return f"rf-{slug}-{stamp}@example.org".lower()

    people: dict[str, Any] = {}
    rows: dict[str, Any] = {}
    await db.connect()
    try:
        people["admin"] = await db.user.create(
            data={"email": email("admin"), "name": "Roster Filters Admin", "role": "ADMIN"}
        )
        people["inspector"] = await db.user.create(
            data={"email": email("inspector"), "name": "Roster Filters Inspector", "role": "INSPECTOR"}
        )
        people["professor"] = await db.user.create(
            data={"email": email("professor"), "name": "Roster Filters Professor", "role": "PROFESSOR"}
        )

        inspector_role_count = await db.user.count(where={"role": "INSPECTOR"})

        for i in range(3):
            await db.user.create(data={
                "email": email(f"cap-probe-{i}"),
                "name": f"Roster Filters Cap Probe {i} {stamp}",
                "role": "FIELD_CONTRIBUTOR",
            })

        tied_at = datetime(2026, 1, 15, 12, 0, 0, tzinfo=UTC)
        rows["inspector"] = await db.designerroster.create(data={
            "email": email("inspector"),
            "fullName": tie_tag,
            "institution": f"Inst-A-{stamp}",
            "isActive": True,
            "firstSeenAt": tied_at,
            "createdAt": tied_at,
            "addedById": people["admin"].id,
        })
        rows["professor"] = await db.designerroster.create(data={
            "email": email("professor"),
            "fullName": tie_tag,
            "institution": f"Inst-B-{stamp}",
            "isActive": True,
            "firstSeenAt": tied_at,
            "createdAt": tied_at,
            "addedById": people["admin"].id,
        })
        rows["neverSignedIn"] = await db.designerroster.create(data={
            "email": email("never-signed-in"),
            "fullName": tie_tag,
            "institution": None,
            "isActive": True,
            "firstSeenAt": None,
            "createdAt": tied_at,
            "addedById": people["admin"].id,
        })

        rows["suspended"] = await db.designerroster.create(data={
            "email": email("suspended"),
            "fullName": f"Roster Filters Suspended {stamp}",
            "institution": f"Inst-A-{stamp}",
            "isActive": False,
            "revokedAt": tied_at + timedelta(days=1),
            "firstSeenAt": tied_at,
            "createdAt": tied_at + timedelta(days=1),
            "addedById": people["admin"].id,
        })

        rows["blankInstitution"] = await db.designerroster.create(data={
            "email": email("blank-institution"),
            "fullName": f"Roster Filters Blank Institution {stamp}",
            "institution": "",
            "isActive": True,
            "firstSeenAt": tied_at,
            "createdAt": tied_at + timedelta(days=2),
            "addedById": people["admin"].id,
        })
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "people": people,
            "rows": rows,
            "stamp": stamp,
            "tie_tag": tie_tag,
            "inspector_role_count": inspector_role_count,
        }


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world: dict[str, Any], slug: str = "admin") -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=world['people'][slug].id)}"}


def _get(client: Any, world: dict[str, Any], path: str, **params: Any) -> Any:
    response = client.get(path, params=params, headers=_headers(world))
    assert response.status_code == 200, response.text
    return response.json()


def _roster(client: Any, world: dict[str, Any], **params: Any) -> dict[str, Any]:
    params.setdefault("search", world["stamp"])
    params.setdefault("pageSize", 100)
    return _get(client, world, ROSTER, **params)


async def test_a_non_admin_cannot_read_the_institutions_endpoint(world, client):
    response = client.get(INSTITUTIONS, headers=_headers(world, "inspector"))
    assert response.status_code == 403, response.text


async def test_stable_sort_holds_across_a_paged_walk_over_a_shared_sort_key_value(world, client):
    ids: list[str] = []
    for page in (1, 2, 3):
        payload = _roster(
            client, world, search=world["tie_tag"], pageSize=1, page=page, sort="added", dir="desc"
        )
        assert payload["total"] == 3, "the tie_tag must isolate exactly the three tied rows"
        assert len(payload["items"]) == 1
        ids.append(payload["items"][0]["id"])

    assert len(set(ids)) == 3, f"a stable total order must not repeat or skip a row: got {ids}"
    assert set(ids) == {
        world["rows"]["inspector"].id,
        world["rows"]["professor"].id,
        world["rows"]["neverSignedIn"].id,
    }
