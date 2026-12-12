import asyncio
import os
import uuid
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.core.db import build_runtime_database_url
from app.core.security import create_access_token, hash_password

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = pytest.mark.skipif(
    not _LOCAL,
    reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
)


def _own_client():
    from prisma import Prisma

    return Prisma(datasource={"url": build_runtime_database_url(_URL, pooled=False)})


def _run(coro_factory):
    async def go():
        client = _own_client()
        await client.connect()
        try:
            return await coro_factory(client)
        finally:
            await client.disconnect()

    return asyncio.run(go())


def _stage_rows(workshop_id: str, entity_key: str | None = None) -> list[dict[str, Any]]:
    where: dict[str, Any] = {"designWorkshopId": workshop_id}
    if entity_key is not None:
        where["entityKey"] = entity_key

    async def read(client):
        rows = await client.dwstageentry.find_many(where=where)
        return [
            {
                "id": row.id,
                "entityKey": row.entityKey,
                "stageKey": row.stageKey,
                "data": row.data,
                "searchText": row.searchText,
                "deletedAt": row.deletedAt,
            }
            for row in rows
        ]

    return _run(read)


def _live_search_text(workshop_id: str, entity_key: str) -> str:
    return " ".join(
        row["searchText"] or ""
        for row in _stage_rows(workshop_id, entity_key)
        if row["deletedAt"] is None
    )


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    email = f"search-text-{uuid.uuid4().hex[:8]}@example.org"

    async def make_user(prisma):
        return await prisma.user.create(data={
            "email": email, "name": "Search Text Test", "role": "ADMIN",
            "passwordHash": hash_password("unused"),
        })

    user = _run(make_user)

    with TestClient(app) as c:
        c.headers.update({"Authorization": f"Bearer {create_access_token(subject=user.id)}"})
        yield c


@pytest.fixture
def workshop(client):
    response = client.post("/api/design-workshops", json={"title": "Search text workshop"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _needle() -> str:
    return f"zqx{uuid.uuid4().hex[:10]}"


def _put_sketch(client, workshop_id, rows, *, emptied=None):
    body: dict[str, Any] = {
        "entries": [
            {"entityKey": "sketch", "ordinal": i, "data": row} for i, row in enumerate(rows)
        ],
        "replaceCollections": True,
    }
    if emptied is not None:
        body["emptiedEntities"] = emptied
    return client.put(
        f"/api/design-workshops/{workshop_id}/stages/SKETCH_DEVELOPMENT", json=body
    )


def test_re_saving_a_row_REPLACES_the_column_rather_than_leaving_the_old_words(client, workshop):
    old, new = _needle(), _needle()
    _put_sketch(client, workshop, [{"_clientKey": "sk-a", "name": f"{old} runner"}])
    _put_sketch(client, workshop, [{"_clientKey": "sk-a", "name": f"{new} runner"}])

    stored = _live_search_text(workshop, "sketch")
    assert new in stored
    assert old not in stored


def test_a_participants_phone_number_never_reaches_the_column(client, workshop):
    name, phone = _needle(), "9876500000"
    response = client.put(
        f"/api/design-workshops/{workshop}/stages/WORKSHOP_PLAN_PARTICIPANTS_OPENING",
        json={
            "entries": [
                {
                    "entityKey": "participant",
                    "ordinal": 0,
                    "data": {"_clientKey": "p-1", "name": name, "phone": phone},
                }
            ],
            "replaceCollections": True,
        },
    )
    assert response.status_code == 200, response.text

    stored = _live_search_text(workshop, "participant")
    assert name in stored, "the artisan's NAME is what a researcher searches for"
    assert phone not in stored


def test_a_stage_answer_is_findable_from_the_search_box(client, workshop):
    needle = _needle()
    _put_sketch(client, workshop, [{"_clientKey": "sk-a", "name": f"{needle} runner"}])

    body = client.get("/api/search", params={"q": needle, "types": "designWorkshops"}).json()
    assert [item["id"] for item in body["designWorkshops"]] == [workshop]


def test_a_deleted_stage_row_stops_being_findable(client, workshop):
    needle = _needle()
    _put_sketch(client, workshop, [{"_clientKey": "sk-a", "name": f"{needle} runner"}])
    removed = _put_sketch(client, workshop, [], emptied=["sketch"]).json()
    assert removed["removed"] == 1, removed

    body = client.get("/api/search", params={"q": needle, "types": "designWorkshops"}).json()
    assert body["designWorkshops"] == []
