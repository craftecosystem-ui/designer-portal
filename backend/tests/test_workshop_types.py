import os
import uuid
from contextlib import suppress
from datetime import UTC, datetime
from typing import Any

import pytest

from app.core.db import db
from app.core.security import create_access_token, hash_password

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
    pytest.mark.anyio,
]

PASSWORD = "workshop-types-test-password"

ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("admin", "ADMIN", "Workshop Types Admin"),
    ("designer", "DESIGNER", "Workshop Types Designer"),
    ("professor", "PROFESSOR", "Workshop Types Professor"),
)


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _stamped_key(stamp: str, suffix: str) -> str:
    return f"TEST_{suffix}_{stamp}".upper()


@pytest.fixture(scope="module")
async def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    people: dict[str, Any] = {}
    made: list[str] = []
    workshops: dict[str, str] = {}

    def address(slug: str) -> str:
        return f"wtypes-{slug}-{stamp}@example.org".lower()

    await db.connect()
    try:
        for slug, role, name in ACCOUNTS:
            people[slug] = await db.user.create(
                data={
                    "email": address(slug),
                    "name": name,
                    "role": role,
                    "passwordHash": hash_password(PASSWORD),
                }
            )
            await db.accessroster.create(
                data={
                    "email": address(slug),
                    "status": "ACTIVE",
                    "notes": "Seeded by tests/test_workshop_types.py; this module is about the "
                    "workshop-type vocabulary, not the platform allow-list.",
                }
            )

        for slug, kind_suffix, deleted in (("inUse", "INUSE", False), ("trashed", "TRASHED", True)):
            workshop = await db.designworkshop.create(
                data={
                    "title": f"Workshop pinning the delete refusal ({slug}) {stamp}",
                    "workshopKind": _stamped_key(stamp, kind_suffix),
                    "createdById": people["admin"].id,
                    "deletedAt": datetime.now(UTC) if deleted else None,
                }
            )
            workshops[slug] = workshop.id
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "people": people,
            "stamp": stamp,
            "made": made,
            "workshops": workshops,
        }

    with suppress(Exception):
        if not db.is_connected():
            await db.connect()
        try:
            for key in made:
                await db.workshoptypeoption.delete_many(where={"key": key})
            for workshop_id in workshops.values():
                await db.designworkshop.delete_many(where={"id": workshop_id})
            for slug, _role, _name in ACCOUNTS:
                await db.accessroster.delete_many(where={"email": address(slug)})
                await db.user.delete_many(where={"email": address(slug)})
        finally:
            await db.disconnect()


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=world['people'][slug].id)}"}


def _key(world: dict[str, Any], suffix: str) -> str:
    return _stamped_key(world["stamp"], suffix)


def _make(client: Any, world: dict[str, Any], *, key: str, **overrides: Any) -> dict[str, Any]:
    body = {"key": key, "label": "A test type", **overrides}
    response = client.post("/api/workshop-types", json=body, headers=_headers(world, "admin"))
    assert response.status_code == 201, response.text
    world["made"].append(key)
    return response.json()


def _by_key(client: Any, world: dict[str, Any]) -> dict[str, dict[str, Any]]:
    response = client.get(
        "/api/workshop-types",
        params={"includeInactive": "true"},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 200, response.text
    return {row["key"]: row for row in response.json()}


async def test_a_designer_may_not_create_a_type_and_is_refused_by_the_SERVER(world, client):
    response = client.post(
        "/api/workshop-types",
        json={"key": _key(world, "FORBIDDEN"), "label": "Should never exist"},
        headers=_headers(world, "designer"),
    )
    assert response.status_code == 403, response.text


async def test_a_professor_outranks_a_designer_and_is_still_refused(world, client):
    response = client.post(
        "/api/workshop-types",
        json={"key": _key(world, "PROFESSOR"), "label": "Should never exist"},
        headers=_headers(world, "professor"),
    )
    assert response.status_code == 403, response.text


async def test_a_designer_may_not_edit_or_delete_a_type(world, client):
    created = _make(client, world, key=_key(world, "GATED"))
    patch = client.patch(
        f"/api/workshop-types/{created['id']}",
        json={"label": "Renamed by somebody who may not"},
        headers=_headers(world, "designer"),
    )
    assert patch.status_code == 403, patch.text
    delete = client.delete(
        f"/api/workshop-types/{created['id']}", headers=_headers(world, "designer")
    )
    assert delete.status_code == 403, delete.text


async def test_an_attempt_to_rename_a_key_is_REFUSED_rather_than_ignored(world, client):
    created = _make(client, world, key=_key(world, "IMMUTABLE"))
    response = client.patch(
        f"/api/workshop-types/{created['id']}",
        json={"key": _key(world, "SOMETHINGELSE"), "label": "Still here"},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 422, response.text
    assert "key" in response.text

    rows = _by_key(client, world)
    assert created["key"] in rows
    assert rows[created["key"]]["label"] == created["label"]


async def test_a_key_that_is_already_taken_answers_409_and_not_500(world, client):
    created = _make(client, world, key=_key(world, "TAKEN"))
    response = client.post(
        "/api/workshop-types",
        json={"key": created["key"], "label": "A second type under one key"},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 409, response.text
    assert created["key"] in response.json()["detail"]


async def test_a_malformed_key_is_refused_with_a_sentence_a_person_can_act_on(world, client):
    for bad in ("design prototype", "design-prototype", "designPrototype", "1_LEADING_DIGIT"):
        response = client.post(
            "/api/workshop-types",
            json={"key": bad, "label": "Should never exist"},
            headers=_headers(world, "admin"),
        )
        assert response.status_code == 422, f"{bad!r} was accepted: {response.text}"
        assert "DESIGN_PROTOTYPE_DEVELOPMENT" in response.text


async def test_a_type_with_a_workshop_under_it_is_REFUSED_and_the_refusal_COUNTS_them(
    world, client
):
    created = _make(client, world, key=_key(world, "INUSE"), label="A type in use")

    response = client.delete(
        f"/api/workshop-types/{created['id']}", headers=_headers(world, "admin")
    )
    assert response.status_code == 409, response.text
    detail = response.json()["detail"]
    assert "1 design workshop" in detail, f"The refusal does not count the workshops: {detail!r}"
    assert "Deactivate" in detail, f"The refusal does not name the remedy: {detail!r}"
    assert created["label"] in detail, f"The refusal does not name the type: {detail!r}"

    assert created["key"] in _by_key(client, world)

    retire = client.patch(
        f"/api/workshop-types/{created['id']}",
        json={"isActive": False},
        headers=_headers(world, "admin"),
    )
    assert retire.status_code == 200, retire.text
    assert retire.json()["isActive"] is False


async def test_a_SOFT_DELETED_workshop_does_not_hold_a_type_hostage(world, client):
    created = _make(client, world, key=_key(world, "TRASHED"))
    response = client.delete(
        f"/api/workshop-types/{created['id']}", headers=_headers(world, "admin")
    )
    assert response.status_code == 204, response.text
