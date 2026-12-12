import os
import uuid
from typing import Any

import pytest

from app.core.db import db
from app.core.security import create_access_token
from app.services.questionnaire_kinds import (
    coerce_kind,
)

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def test_coerce_accepts_silence_normalises_case_and_refuses_anything_else() -> None:
    assert coerce_kind(None) is None
    assert coerce_kind("") is None
    assert coerce_kind("   ") is None
    assert coerce_kind(" market_survey ") == "MARKET_SURVEY"
    with pytest.raises(ValueError) as raised:
        coerce_kind("SOMETHING_ELSE")
    assert "MARKET_SURVEY" in str(raised.value)
    assert "WORKSHOP_INTERVIEW" in str(raised.value)


pytestmark = pytest.mark.anyio


@pytest.fixture(scope="module")
async def env():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    people: dict[str, Any] = {}
    await db.connect()
    try:
        for slug, role, name in (
            ("admin", "ADMIN", "Kind Admin"),
            ("designer", "DESIGNER", "Kind Designer"),
            ("professor", "PROFESSOR", "Kind Professor"),
        ):
            people[slug] = await db.user.create(
                data={"email": f"qkind-{slug}-{stamp}@example.org", "name": name, "role": role}
            )
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {"client": client, "people": people, "stamp": stamp}


def _as(env: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=env['people'][slug].id)}"}


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
async def test_several_questionnaires_attach_to_one_workshop(env) -> None:
    client = env["client"]
    workshop = client.post(
        "/api/design-workshops",
        json={"title": f"Two questionnaires {env['stamp']}"},
        headers=_as(env, "admin"),
    )
    assert workshop.status_code == 201, workshop.text
    workshop_id = workshop.json()["id"]

    made = []
    for title, kind in (("The artisans", "WORKSHOP_INTERVIEW"), ("The shopkeepers", "MARKET_SURVEY")):
        response = client.post(
            "/api/questionnaires",
            json={"title": title, "designWorkshopId": workshop_id, "kind": kind},
            headers=_as(env, "admin"),
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["designWorkshopId"] == workshop_id
        assert body["kind"] == kind
        made.append(body["id"])

    listed = client.get(
        f"/api/questionnaires?designWorkshopId={workshop_id}&pageSize=50", headers=_as(env, "admin")
    )
    assert listed.status_code == 200, listed.text
    rows = {row["id"]: row for row in listed.json()["items"]}
    assert set(made) <= set(rows), "one of the two questionnaires is no longer attached"
    assert {rows[q]["kind"] for q in made} == {"WORKSHOP_INTERVIEW", "MARKET_SURVEY"}
    assert {rows[q]["kindLabel"] for q in made} == {"Workshop interview", "Market survey"}


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
async def test_a_bad_kind_is_a_422_at_every_door(env) -> None:
    client = env["client"]
    created = client.post(
        "/api/questionnaires", json={"title": "Kind doors"}, headers=_as(env, "designer")
    )
    assert created.status_code == 201, created.text
    questionnaire_id = created.json()["id"]

    assert (
        client.post(
            "/api/questionnaires",
            json={"title": "Nope", "kind": "NOT_A_KIND"},
            headers=_as(env, "designer"),
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/questionnaires/{questionnaire_id}",
            json={"kind": "NOT_A_KIND"},
            headers=_as(env, "designer"),
        ).status_code
        == 422
    )
    upload = client.post(
        "/api/questionnaires/upload",
        files={"file": ("form.xlsx", b"not a workbook", "application/octet-stream")},
        data={"kind": "NOT_A_KIND"},
        headers=_as(env, "designer"),
    )
    assert upload.status_code == 422, upload.text


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
async def test_the_create_is_one_transaction(env) -> None:
    from unittest.mock import patch as mock_patch

    client = env["client"]
    title = f"Transactional create {uuid.uuid4().hex[:8]}"

    def _rows_titled(name: str) -> list[dict[str, Any]]:
        found = client.get(
            f"/api/questionnaires?search={name}&activeOnly=false&pageSize=50",
            headers=_as(env, "designer"),
        )
        assert found.status_code == 200, found.text
        return [row for row in found.json()["items"] if row["title"] == name]

    assert _rows_titled(title) == []

    payload = {
        "title": title,
        "sections": [
            {"title": "About the loom", "questions": [{"prompt": "How many looms do you own?"}]},
            {"title": "About the yarn", "questions": [{"prompt": "Where is the yarn bought?"}]},
        ],
    }

    async def _explode(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("the connection went away mid-write")

    with mock_patch(
        "prisma.actions.QuestionnaireFormQuestionActions.create_many", side_effect=_explode
    ):
        response = client.post("/api/questionnaires", json=payload, headers=_as(env, "designer"))
    assert response.status_code >= 500

    assert _rows_titled(title) == [], (
        "the failed create left a Questionnaire row behind. The row, its sections and its questions "
        "must be one transaction — a half-written instrument is worse than none, because it is "
        "indistinguishable from a whole one."
    )


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
async def test_a_create_with_sections_still_writes_the_whole_tree(env) -> None:
    client = env["client"]
    response = client.post(
        "/api/questionnaires",
        json={
            "title": f"Whole tree {uuid.uuid4().hex[:6]}",
            "sections": [
                {
                    "title": "About the loom",
                    "questions": [{"prompt": "How many looms?"}, {"prompt": "How old is the oldest?"}],
                },
                {"title": "About the yarn", "questions": [{"prompt": "Where is the yarn bought?"}]},
            ],
        },
        headers=_as(env, "designer"),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    sections = {section["title"]: section for section in body["sections"]}
    assert set(sections) == {"About the loom", "About the yarn"}
    assert [q["prompt"] for q in sections["About the loom"]["questions"]] == [
        "How many looms?",
        "How old is the oldest?",
    ]
    assert [q["prompt"] for q in sections["About the yarn"]["questions"]] == [
        "Where is the yarn bought?"
    ]
    assert body["questionCount"] == 3


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
async def test_two_sections_with_one_title_do_not_collide(env) -> None:
    client = env["client"]
    response = client.post(
        "/api/questionnaires",
        json={
            "title": f"Same titles {uuid.uuid4().hex[:6]}",
            "sections": [
                {"title": "Materials", "questions": [{"prompt": "Which fibre?"}]},
                {"title": "Materials", "questions": [{"prompt": "Bought where?"}]},
            ],
        },
        headers=_as(env, "designer"),
    )
    assert response.status_code == 201, response.text
    codes = [section["code"] for section in response.json()["sections"]]
    assert len(set(codes)) == 2, codes
