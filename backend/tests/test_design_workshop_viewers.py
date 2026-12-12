import json
import os
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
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

PASSWORD = "viewer-test-password"

STAGE_1 = "WORKSHOP_SETUP"

ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("admin", "ADMIN", "Viewer Admin"),
    ("creator", "ADMIN", "Workshop Creator"),
    ("colleague", "DESIGNER", "Second Designer"),
    ("outsider", "DESIGNER", "Unrelated Designer"),
    ("suspended", "DESIGNER", "Suspended Designer"),
    ("unlisted", "DESIGNER", "Never Empanelled Designer"),
    ("researcher", "RESEARCHER", "Ordinary Researcher"),
    ("professor", "PROFESSOR", "Senior Professor"),
    ("shouty", "DESIGNER", "Shouting Designer"),
)

ROSTER: tuple[tuple[str, bool], ...] = (
    ("creator", True),
    ("colleague", True),
    ("outsider", True),
    ("suspended", False),
    ("shouty", True),
)

ACCESS_STATES: tuple[tuple[str, str, str, bool], ...] = (
    ("accessSuspended", "DESIGNER", "SUSPENDED", True),
    ("accessRejected", "ADMIN", "REJECTED", True),
    ("accessMaster", "MASTER_ADMIN", "SUSPENDED", True),
    ("accessConfiguredMaster", "ADMIN", "SUSPENDED", True),
    ("accessPending", "DESIGNER", "PENDING", True),
    ("accessUnempanelled", "DESIGNER", "SUSPENDED", False),
)

ACCESS_BARRED_SLUGS = ("accessSuspended", "accessRejected")


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    name_token = f"Nabakalebara{uuid.uuid4().hex[:8]}"
    tie_token = f"Sambalpuri{uuid.uuid4().hex[:8]}"

    def address(slug: str) -> str:
        return f"dwviewer-{slug}-{stamp}@example.org".lower()

    def barred_address(slug: str) -> str:
        return f"dwviewer-{slug}-{stamp}@barred.example.org".lower()

    def stored_address(slug: str) -> str:
        return address(slug).upper() if slug == "shouty" else address(slug)

    def display_name(slug: str, name: str) -> str:
        return f"{name} {name_token}" if slug == "outsider" else name

    people: dict[str, Any] = {}
    await db.connect()
    try:
        for slug, role, name in ACCOUNTS:
            people[slug] = await db.user.create(data={
                "email": stored_address(slug),
                "name": display_name(slug, name),
                "role": role,
                "passwordHash": hash_password(PASSWORD),
            })
        tied_slugs: list[str] = []
        for index, letter in enumerate("hgfedcba"):
            slug = f"tied{index}"
            tied_slugs.append(slug)
            people[slug] = await db.user.create(data={
                "id": f"cmtie{stamp}{letter * 12}",
                "email": f"dwviewer-{slug}-{stamp}@tied.example.org",
                "name": f"Tied Name {tie_token}",
                "role": "ADMIN",
                "passwordHash": hash_password(PASSWORD),
            })
        for slug, is_active in ROSTER:
            await db.designerroster.create(data={
                "email": address(slug),
                "fullName": f"Roster row for {slug}",
                "institution": "Directorate of Handicrafts",
                "isActive": is_active,
                "revokedAt": None if is_active else datetime.now(UTC),
                "addedById": people["admin"].id,
            })
        for slug, role, state, empanelled in ACCESS_STATES:
            people[slug] = await db.user.create(data={
                "name": f"Allowlist {slug.removeprefix('access')}",
                "email": barred_address(slug),
                "role": role,
                "passwordHash": hash_password(PASSWORD),
            })
            await db.accessroster.create(data={"email": barred_address(slug), "status": state})
            if role == "DESIGNER" and empanelled:
                await db.designerroster.create(data={
                    "email": barred_address(slug),
                    "fullName": f"Roster row for {slug}",
                    "institution": "Directorate of Handicrafts",
                    "isActive": True,
                    "addedById": people["admin"].id,
                })
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "people": people,
            "address": address,
            "barred_address": barred_address,
            "stored_address": stored_address,
            "stamp": stamp,
            "name_token": name_token,
            "tie_token": tie_token,
            "tied_slugs": tied_slugs,
        }


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world: dict[str, Any], slug: str) -> dict[str, str]:
    user = world["people"][slug]
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _make_workshop(world: dict[str, Any], title: str) -> str:
    response = world["client"].post(
        "/api/design-workshops",
        json={"title": title},
        headers=_headers(world, "creator"),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _grant(world: dict[str, Any], workshop_id: str, slugs: list[str]):
    return world["client"].put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [world["people"][s].id for s in slugs]},
        headers=_headers(world, "admin"),
    )


def test_a_colleague_with_no_grant_still_cannot_open_the_workshop(world, client):
    workshop_id = _make_workshop(world, "Ikat, no grant")
    response = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "outsider"))
    assert response.status_code == 404
    assert response.json()["detail"] == "Record not found"


def test_a_granted_colleague_can_open_the_workshop(world, client):
    workshop_id = _make_workshop(world, "Ikat, granted")
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200

    response = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "colleague"))
    assert response.status_code == 200, response.text
    assert response.json()["id"] == workshop_id


def test_a_grant_carries_stage_writes(world, client):
    workshop_id = _make_workshop(world, "Ikat, co-written")
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200

    response = client.put(
        f"/api/design-workshops/{workshop_id}/stages/{STAGE_1}",
        json={"entries": [], "replaceCollections": False},
        headers=_headers(world, "colleague"),
    )
    assert response.status_code == 200, response.text


def test_a_grant_does_not_carry_delete(world, client):
    workshop_id = _make_workshop(world, "Ikat, undeletable by guest")
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200

    response = client.delete(
        f"/api/design-workshops/{workshop_id}", headers=_headers(world, "colleague")
    )
    assert response.status_code == 403, response.text

    still = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "creator"))
    assert still.status_code == 200


def test_a_grant_does_not_carry_the_power_to_re_grant(world, client):
    workshop_id = _make_workshop(world, "Ikat, no onward grants")
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200

    read = client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, "colleague")
    )
    assert read.status_code == 403, read.text

    write = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [world["people"]["outsider"].id]},
        headers=_headers(world, "colleague"),
    )
    assert write.status_code == 403, write.text

    rows = client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, "admin")
    ).json()["viewers"]
    assert [row["userId"] for row in rows] == [world["people"]["colleague"].id]


def test_the_creator_keeps_their_own_workshop_when_the_viewer_set_is_emptied(world, client):
    workshop_id = _make_workshop(world, "Ikat, emptied")
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200
    assert _grant(world, workshop_id, []).status_code == 200

    mine = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "creator"))
    assert mine.status_code == 200

    gone = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "colleague"))
    assert gone.status_code == 404


def test_the_put_replaces_the_whole_set_and_is_idempotent(world, client):
    workshop_id = _make_workshop(world, "Ikat, replaced")

    first = _grant(world, workshop_id, ["colleague", "outsider"])
    assert first.status_code == 200, first.text
    assert sorted(row["userId"] for row in first.json()["viewers"]) == sorted(
        [world["people"]["colleague"].id, world["people"]["outsider"].id]
    )

    again = _grant(world, workshop_id, ["colleague", "outsider"])
    assert again.status_code == 200, again.text
    assert sorted(row["userId"] for row in again.json()["viewers"]) == sorted(
        [world["people"]["colleague"].id, world["people"]["outsider"].id]
    )

    narrowed = _grant(world, workshop_id, ["colleague"])
    assert narrowed.status_code == 200, narrowed.text
    assert [row["userId"] for row in narrowed.json()["viewers"]] == [world["people"]["colleague"].id]


def test_an_unknown_user_id_is_a_422_that_names_it(world, client):
    workshop_id = _make_workshop(world, "Ikat, bad id")
    bogus = "ckzzzzzzzzzzzzzzzzzzzzzzz"

    response = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [world["people"]["colleague"].id, bogus]},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 422, response.text
    assert bogus in str(response.json()["detail"])

    rows = client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, "admin")
    ).json()["viewers"]
    assert rows == []


@pytest.mark.parametrize(
    ("label", "bad_id"),
    [
        ("nul byte", "ck\x00zzzzzzzzzzzzzzzzzzzzzz"),
        ("lone surrogate", "ck\ud800zzzzzzzzzzzzzzzzzzzzzz"),
    ],
)
def test_an_id_postgres_cannot_hold_is_a_422_not_a_500(world, client, label, bad_id):
    workshop_id = _make_workshop(world, f"Ikat, {label}")

    body = json.dumps(
        {"userIds": [world["people"]["colleague"].id, bad_id]}, ensure_ascii=True
    )
    response = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        content=body,
        headers={**_headers(world, "admin"), "Content-Type": "application/json"},
    )
    assert response.status_code == 422, response.text

    rows = client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, "admin")
    ).json()["viewers"]
    assert rows == []


@pytest.mark.parametrize(
    "slug",
    [
        "researcher",
        "suspended",
        "unlisted",
    ],
)
def test_an_ineligible_account_is_a_422_that_names_it(world, client, slug):
    workshop_id = _make_workshop(world, f"Ikat, ineligible {slug}")

    response = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [world["people"][slug].id]},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 422, response.text
    detail = str(response.json()["detail"])
    assert world["address"](slug) in detail or world["people"][slug].id in detail


def test_the_list_length_is_bounded(world, client):
    workshop_id = _make_workshop(world, "Ikat, unbounded")

    response = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [f"id{n}" for n in range(500)]},
        headers=_headers(world, "admin"),
    )
    assert response.status_code == 422, response.text


def _eligible(world: dict[str, Any], **params: Any):
    return world["client"].get(
        "/api/design-workshops/eligible-viewers",
        params=params,
        headers=_headers(world, "admin"),
    )


def _barred_term(world: dict[str, Any]) -> str:
    return f"-{world['stamp']}@barred.example.org"


@pytest.mark.parametrize("slug", ACCESS_BARRED_SLUGS)
def test_an_account_the_allow_list_bars_is_neither_offered_nor_granted(world, client, slug):
    person = world["people"][slug]

    offered = _eligible(world, search=_barred_term(world))
    assert offered.status_code == 200, offered.text
    assert person.id not in {row["id"] for row in offered.json()["users"]}
    by_address = _eligible(world, search=person.email)
    assert by_address.json()["users"] == []

    workshop_id = _make_workshop(world, f"Ikat, allow-list {slug}")
    refused = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [person.id]},
        headers=_headers(world, "admin"),
    )
    assert refused.status_code == 422, refused.text
    detail = str(refused.json()["detail"])
    assert person.email in detail

    assert "access" in detail.lower()
    assert "designer roster" not in detail.lower(), (
        "the allow-list refusal must not send an admin to the empanelment screen"
    )


@pytest.mark.parametrize("slug", ["colleague", "outsider", "researcher", "professor"])
def test_only_an_admin_may_administer_viewers(world, client, slug):
    workshop_id = _make_workshop(world, f"Ikat, admin only {slug}")

    assert client.get(
        f"/api/design-workshops/{workshop_id}/viewers", headers=_headers(world, slug)
    ).status_code == 403
    assert client.get(
        "/api/design-workshops/eligible-viewers", headers=_headers(world, slug)
    ).status_code == 403
    assert client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": []},
        headers=_headers(world, slug),
    ).status_code == 403


def _make_questionnaire(world: dict[str, Any], workshop_id: str | None, title: str) -> str:
    body: dict[str, Any] = {"title": title}
    if workshop_id:
        body["designWorkshopId"] = workshop_id
    response = world["client"].post(
        "/api/questionnaires", json=body, headers=_headers(world, "creator")
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_an_ungranted_designer_still_cannot_see_the_questionnaire(world, client):
    workshop_id = _make_workshop(world, "Questionnaire refusal")
    questionnaire_id = _make_questionnaire(world, workshop_id, "Not yours")

    listed = client.get("/api/questionnaires", headers=_headers(world, "outsider"))
    assert questionnaire_id not in {row["id"] for row in listed.json()["items"]}


def test_deleting_the_workshop_ends_the_grants_reach_into_its_questionnaire(world, client):
    workshop_id = _make_workshop(world, "Deleted workshop, live questionnaire")
    questionnaire_id = _make_questionnaire(world, workshop_id, "Survives its workshop")
    started = client.post(
        f"/api/questionnaires/{questionnaire_id}/entries",
        json={"respondentName": "Ramesh Sahu"},
        headers=_headers(world, "creator"),
    )
    assert started.status_code == 201, started.text
    assert _grant(world, workshop_id, ["colleague"]).status_code == 200

    live = client.get(f"/api/questionnaires/{questionnaire_id}", headers=_headers(world, "colleague"))
    assert "Ramesh Sahu" in [e.get("respondentName") for e in live.json().get("entries", [])]
    assert (
        client.get(
            f"/api/questionnaires/{questionnaire_id}/xlsx", headers=_headers(world, "colleague")
        ).status_code
        == 200
    )

    deleted = client.delete(
        f"/api/design-workshops/{workshop_id}", headers=_headers(world, "admin")
    )
    assert deleted.status_code == 204, deleted.text

    gone = client.get(f"/api/design-workshops/{workshop_id}", headers=_headers(world, "colleague"))
    assert gone.status_code == 404

    read = client.get(f"/api/questionnaires/{questionnaire_id}", headers=_headers(world, "colleague"))
    assert read.status_code == 200, "the FORM stays readable by any designer — that is the policy"
    names = [entry.get("respondentName") for entry in read.json().get("entries", [])]
    assert "Ramesh Sahu" not in names, (
        "a viewer of a DELETED workshop was still handed the respondent's name"
    )

    workbook = client.get(
        f"/api/questionnaires/{questionnaire_id}/xlsx", headers=_headers(world, "colleague")
    )
    assert workbook.status_code == 403, (
        "the lossless workbook of every sitting outlived the workshop the grant was about"
    )


def test_an_outsider_still_cannot_read_the_sittings_or_the_workbook(world, client):
    workshop_id = _make_workshop(world, "Sittings refusal")
    questionnaire_id = _make_questionnaire(world, workshop_id, "Outsider refusal")
    started = client.post(
        f"/api/questionnaires/{questionnaire_id}/entries",
        json={"respondentName": "Sunil Bhoi"},
        headers=_headers(world, "creator"),
    )
    assert started.status_code == 201, started.text

    read = client.get(
        f"/api/questionnaires/{questionnaire_id}", headers=_headers(world, "outsider")
    )
    assert read.status_code == 200, "the FORM stays readable by any designer — that is the policy"
    names = [entry.get("respondentName") for entry in read.json().get("entries", [])]
    assert "Sunil Bhoi" not in names, "an outsider was handed the respondent's name"

    workbook = client.get(
        f"/api/questionnaires/{questionnaire_id}/xlsx", headers=_headers(world, "outsider")
    )
    assert workbook.status_code == 403
