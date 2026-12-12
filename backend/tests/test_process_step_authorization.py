import os
import uuid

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


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def env():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        owner = await db.user.create(data={
            "email": f"step-owner-{stamp}@example.org", "name": "Step Owner",
            "role": "DESIGNER", "passwordHash": hash_password("unused"),
        })
        stranger = await db.user.create(data={
            "email": f"step-stranger-{stamp}@example.org", "name": "Step Stranger",
            "role": "DESIGNER", "passwordHash": hash_password("unused"),
        })
        admin = await db.user.create(data={
            "email": f"step-admin-{stamp}@example.org", "name": "Step Admin",
            "role": "ADMIN", "passwordHash": hash_password("unused"),
        })
        product = await db.productdocumentation.create(data={
            "craftName": "Block printing", "place": "Bagru", "artisanName": "Ramesh Kumar",
            "productName": "Printed cotton yardage", "createdById": owner.id,
        })
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "owner": create_access_token(subject=owner.id),
            "stranger": create_access_token(subject=stranger.id),
            "admin": create_access_token(subject=admin.id),
            "owner_id": owner.id,
            "stranger_id": stranger.id,
            "product_id": product.id,
        }


class _As:
    def __init__(self, client, token: str) -> None:
        self._client = client
        self._headers = {"Authorization": f"Bearer {token}"}

    def get(self, url: str):
        return self._client.get(url, headers=self._headers)

    def post(self, url: str, json: dict):
        return self._client.post(url, json=json, headers=self._headers)

    def patch(self, url: str, json: dict):
        return self._client.patch(url, json=json, headers=self._headers)


@pytest.fixture
def owner_client(env):
    return _As(env["client"], env["owner"])


@pytest.fixture
def stranger_client(env):
    return _As(env["client"], env["stranger"])


THREE_STEPS = [
    {"name": "Wash the cloth", "stepType": "SEQUENTIAL", "sortOrder": 1},
    {"name": "Print the border", "stepType": "SEQUENTIAL", "sortOrder": 2},
    {"name": "Sun-dry", "stepType": "SEQUENTIAL", "sortOrder": 3},
]


def _process(env, client, *, notes: str | None = None) -> dict:
    response = client.post("/api/processes", json={
        "name": "Bagru printing sequence",
        "productId": env["product_id"],
        "notes": notes,
        "steps": THREE_STEPS,
    })
    assert response.status_code == 201, response.text
    body = response.json()
    assert [s["name"] for s in body["steps"]] == [s["name"] for s in THREE_STEPS]
    return body


def _step_names(client, process_id: str) -> list[str]:
    response = client.get(f"/api/processes/{process_id}")
    assert response.status_code == 200, response.text
    return [s["name"] for s in response.json()["steps"]]


def _resend(process: dict) -> list[dict]:
    return [
        {
            "id": step["id"],
            "name": step["name"],
            "stepType": step["stepType"],
            "sortOrder": step["sortOrder"],
            "notes": step["notes"],
        }
        for step in process["steps"]
    ]


def test_a_stranger_cannot_empty_the_step_list_of_a_process_they_did_not_create(
    env, owner_client, stranger_client
):
    process = _process(env, owner_client)

    response = stranger_client.patch(f"/api/processes/{process['id']}", json={"steps": []})

    assert response.status_code == 403, response.text
    assert "steps" in response.json()["detail"]
    assert _step_names(owner_client, process["id"]) == [s["name"] for s in THREE_STEPS], (
        "the steps were deleted by an account that may not touch them"
    )


def test_a_stranger_cannot_delete_one_step_through_the_form_either(
    env, owner_client, stranger_client
):
    process = _process(env, owner_client)
    remaining = _resend(process)[:-1]

    response = stranger_client.patch(f"/api/processes/{process['id']}", json={
        "name": process["name"],
        "productId": env["product_id"],
        "preProcessAvailable": process["preProcessAvailable"],
        "notes": process["notes"],
        "status": process["status"],
        "steps": remaining,
    })

    assert response.status_code == 403, response.text
    assert _step_names(owner_client, process["id"]) == [s["name"] for s in THREE_STEPS]


def test_a_stranger_cannot_rename_a_step_somebody_else_recorded(env, owner_client, stranger_client):
    process = _process(env, owner_client)
    edited = _resend(process)
    edited[1]["name"] = "Print the WHOLE cloth"

    response = stranger_client.patch(f"/api/processes/{process['id']}", json={"steps": edited})

    assert response.status_code == 403, response.text
    assert _step_names(owner_client, process["id"])[1] == "Print the border"


def _step_revisions(client, process_id: str) -> list[dict]:
    response = client.get(
        f"/api/data-access/revisions?recordType=process&recordId={process_id}"
    )
    assert response.status_code == 200, response.text
    return [row for row in response.json() if "steps" in row["changes"]]


def test_deleting_a_step_writes_a_revision_naming_what_was_there(env, owner_client):
    process = _process(env, owner_client)
    kept = _resend(process)[:1]

    response = owner_client.patch(f"/api/processes/{process['id']}", json={"steps": kept})
    assert response.status_code == 200, response.text

    revisions = _step_revisions(owner_client, process["id"])
    assert revisions, "no RecordRevision names the step list"
    change = revisions[-1]["changes"]["steps"]
    assert [s["name"] for s in change["old"]] == [s["name"] for s in THREE_STEPS]
    assert [s["name"] for s in change["new"]] == ["Wash the cloth"]
    assert {s["id"] for s in change["old"]} == {s["id"] for s in process["steps"]}
    assert revisions[-1]["editedById"] == env["owner_id"]


def test_a_refused_step_deletion_does_not_leave_the_field_half_saved(
    env, owner_client, stranger_client
):
    process = _process(env, owner_client, notes=None)

    response = stranger_client.patch(f"/api/processes/{process['id']}", json={
        "notes": "This note must not survive the refusal.",
        "steps": _resend(process)[:-1],
    })
    assert response.status_code == 403, response.text

    detail = owner_client.get(f"/api/processes/{process['id']}").json()
    assert detail["notes"] is None, "a refused request persisted the field it also carried"
    assert [s["name"] for s in detail["steps"]] == [s["name"] for s in THREE_STEPS]
