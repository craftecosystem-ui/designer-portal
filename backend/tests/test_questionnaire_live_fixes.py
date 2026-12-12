import os
import uuid
from typing import Any

import pytest

from app.core.db import db
from app.core.security import create_access_token
from app.services.questionnaire_xlsx import build_questionnaire_workbook

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
    pytest.mark.anyio,
]

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def env():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    people: dict[str, Any] = {}
    await db.connect()
    try:
        for slug, role, name in (
            ("owner", "DESIGNER", "Form Owner"),
            ("colleague", "DESIGNER", "Colleague Designer"),
            ("stranger", "DESIGNER", "Stranger Designer"),
            ("admin", "ADMIN", "Content Admin"),
        ):
            people[slug] = await db.user.create(
                data={"email": f"qlive-{slug}-{stamp}@example.org", "name": name, "role": role}
            )
    finally:
        await db.disconnect()
    with TestClient(app) as client:
        yield {"client": client, "people": people, "stamp": stamp}


def _as(env: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=env['people'][slug].id)}"}


def _form(env: dict[str, Any], prompts: list[str]) -> dict[str, Any]:
    made = env["client"].post(
        "/api/questionnaires",
        json={
            "title": f"Live fixes {uuid.uuid4().hex[:6]} {env['stamp']}",
            "sections": [
                {"code": "A", "title": "About the loom", "questions": [{"prompt": p} for p in prompts]}
            ],
        },
        headers=_as(env, "owner"),
    )
    assert made.status_code == 201, made.text
    return made.json()


def _ids(form: dict[str, Any]) -> dict[str, str]:
    return {q["prompt"]: q["id"] for s in form["sections"] for q in s["questions"]}


def _sitting(env: dict[str, Any], form: dict[str, Any], slug: str = "owner") -> str:
    made = env["client"].post(
        f"/api/questionnaires/{form['id']}/entries",
        json={"respondentName": "Kamala Devi"},
        headers=_as(env, slug),
    )
    assert made.status_code == 201, made.text
    return made.json()["id"]


def _put(env, form, entry_id, answers, slug="owner"):
    return env["client"].put(
        f"/api/questionnaires/{form['id']}/entries/{entry_id}/answers",
        json={"answers": answers},
        headers=_as(env, slug),
    )


def _reupload(env, form, keep: list[tuple[str, str]], slug: str, answers=None, labels=None):
    workbook = build_questionnaire_workbook(
        title=form["title"],
        description=None,
        questionnaire_id=form["id"],
        version=form.get("version", 1),
        sections=[
            {
                "code": "A",
                "title": "About the loom",
                "questions": [
                    {"id": qid, "prompt": prompt, "answers": (answers or {}).get(qid, {})}
                    for qid, prompt in keep
                ],
            }
        ],
        entry_labels=labels,
    )
    return env["client"].post(
        f"/api/questionnaires/{form['id']}/upload",
        files={"file": ("edit.xlsx", workbook, XLSX_MIME)},
        headers=_as(env, slug),
    )


def _read(env, form, slug="owner") -> dict[str, Any]:
    got = env["client"].get(
        f"/api/questionnaires/{form['id']}", params={"includeRetired": True}, headers=_as(env, slug)
    )
    assert got.status_code == 200, got.text
    return {q["id"]: q for s in got.json()["sections"] for q in s["questions"]}


def test_the_authors_re_upload_removes_the_questions_it_leaves_out(env):
    form = _form(env, ["How many looms?", "Who taught you?", "Which dyes?"])
    ids = _ids(form)
    entry_id = _sitting(env, form)
    saved = _put(env, form, entry_id, [{"questionId": ids["Which dyes?"], "answerText": "Indigo"}])
    assert saved.status_code == 200, saved.text
    response = _reupload(env, form, [(ids["How many looms?"], "How many looms?")], slug="owner")
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    assert report["kept"] == 0
    assert report["removed"] == 1 and report["retired"] == 1
    stored = _read(env, form)
    assert ids["Who taught you?"] not in stored
    assert stored[ids["Which dyes?"]]["isActive"] is False


def test_another_designers_re_upload_is_refused_and_removes_nothing(env):
    form = _form(env, ["How many looms?", "Who taught you?"])
    ids = _ids(form)
    response = _reupload(env, form, [(ids["How many looms?"], "How many looms?")], slug="stranger")
    assert response.status_code == 403, response.text
    stored = _read(env, form)
    assert all(stored[qid]["isActive"] for qid in ids.values())


def test_a_notes_only_answer_retires_its_question_on_every_removal_path(env):
    form = _form(env, ["How many looms?", "Declined on re-upload", "Declined on delete"])
    ids = _ids(form)
    entry_id = _sitting(env, form)
    saved = _put(
        env,
        form,
        entry_id,
        [
            {"questionId": ids["Declined on re-upload"], "notes": "Declined to say"},
            {"questionId": ids["Declined on delete"], "notes": "Ask the son"},
        ],
    )
    assert saved.status_code == 200, saved.text

    removed = env["client"].delete(
        f"/api/questionnaires/{form['id']}/questions/{ids['Declined on delete']}",
        headers=_as(env, "admin"),
    )
    assert removed.status_code == 200, removed.text
    assert removed.json()["action"] == "retired"

    response = _reupload(env, form, [(ids["How many looms?"], "How many looms?")], slug="admin")
    assert response.status_code == 200, response.text
    assert response.json()["report"]["retired"] == 1
    stored = _read(env, form)
    assert stored[ids["Declined on re-upload"]]["isActive"] is False
    assert stored[ids["Declined on delete"]]["isActive"] is False


def test_answers_typed_into_a_re_uploaded_file_are_reported_not_dropped_silently(env):
    form = _form(env, ["How many looms?"])
    ids = _ids(form)
    qid = ids["How many looms?"]
    response = _reupload(
        env, form, [(qid, "How many looms?")], slug="owner", answers={qid: {"R": "Twelve"}},
        labels=["R"],
    )
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    assert report["answersNotImported"] == 1
    assert any("not imported" in p["reason"] for p in report["problems"])


def test_an_empty_batch_is_refused_and_a_stranger_gets_only_their_own_rows_back(env):
    form = _form(env, ["How many looms?", "Who taught you?"])
    ids = _ids(form)
    entry_id = _sitting(env, form)
    assert _put(env, form, entry_id, [{"questionId": ids["How many looms?"], "answerText": "12"}]).status_code == 200

    empty = _put(env, form, entry_id, [], slug="stranger")
    assert empty.status_code == 422, empty.text

    mine = _put(
        env, form, entry_id, [{"questionId": ids["Who taught you?"], "answerText": "Uncle"}],
        slug="stranger",
    )
    assert mine.status_code == 200, mine.text
    returned = mine.json()["answers"]
    assert [a["questionId"] for a in returned] == [ids["Who taught you?"]]

    owner = _put(env, form, entry_id, [{"questionId": ids["How many looms?"], "answerText": "12"}])
    assert {a["questionId"] for a in owner.json()["answers"]} == set(ids.values())
