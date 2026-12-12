import os
import uuid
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
            ("lead", "DESIGNER", "Reuse Lead Designer"),
            ("outsider", "DESIGNER", "Unrelated Reuse Designer"),
            ("admin", "ADMIN", "Reuse Admin"),
        ):
            people[slug] = await db.user.create(
                data={
                    "email": f"qreuse-{slug}-{stamp}@example.org",
                    "name": name,
                    "role": role,
                }
            )
        for slug in ("lead", "outsider"):
            await db.designerroster.create(
                data={
                    "email": f"qreuse-{slug}-{stamp}@example.org",
                    "fullName": people[slug].name,
                    "institution": "Directorate of Handicrafts",
                    "isActive": True,
                    "addedById": people["admin"].id,
                }
            )
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {"client": client, "people": people, "stamp": stamp}


@pytest.fixture
def client(env):
    return env["client"]


def _as(env: dict[str, Any], slug: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=env['people'][slug].id)}"}


INSTRUMENT = [
    {
        "code": "A",
        "title": "About the loom",
        "questions": [
            {"prompt": "How many looms do you own?", "helpText": "Working looms only.", "isRequired": True},
            {"prompt": "How old is the oldest one?"},
        ],
    },
    {
        "code": "B",
        "title": "About the yarn",
        "questions": [{"prompt": "Where is the yarn bought?", "isRequired": True}],
    },
]


def _workshop(client, env, title: str, slug: str = "lead") -> str:
    response = client.post(
        "/api/design-workshops", json={"title": title}, headers=_as(env, "admin")
    )
    assert response.status_code == 201, response.text
    workshop_id = response.json()["id"]
    granted = client.put(
        f"/api/design-workshops/{workshop_id}/viewers",
        json={"userIds": [env["people"][slug].id]},
        headers=_as(env, "admin"),
    )
    assert granted.status_code == 200, granted.text
    return workshop_id


def _questionnaire(
    client,
    env,
    title: str,
    *,
    workshop_id: str | None = None,
    slug: str = "lead",
    description: str | None = None,
    sections: list[dict[str, Any]] | None = None,
) -> dict:
    body: dict[str, Any] = {
        "title": title,
        "sections": INSTRUMENT if sections is None else sections,
    }
    if workshop_id is not None:
        body["designWorkshopId"] = workshop_id
    if description is not None:
        body["description"] = description
    response = client.post("/api/questionnaires", json=body, headers=_as(env, slug))
    assert response.status_code == 201, response.text
    return response.json()


def _titles_owned_by(client, env, slug: str = "lead") -> list[str]:
    response = client.get(
        "/api/questionnaires?mineOnly=true&activeOnly=false&pageSize=100", headers=_as(env, slug)
    )
    assert response.status_code == 200, response.text
    return [row["title"] for row in response.json()["items"]]


def _prompts(form: dict) -> list[tuple[str, str]]:
    return [
        (section["code"], question["prompt"])
        for section in form["sections"]
        for question in section["questions"]
    ]


def _answered_sitting(client, env, form: dict, *, respondent: str, slug: str = "lead") -> str:
    entry = client.post(
        f"/api/questionnaires/{form['id']}/entries",
        json={"respondentName": respondent},
        headers=_as(env, slug),
    )
    assert entry.status_code == 201, entry.text
    entry_id = entry.json()["id"]
    saved = client.put(
        f"/api/questionnaires/{form['id']}/entries/{entry_id}/answers",
        json={
            "answers": [
                {"questionId": form["sections"][0]["questions"][0]["id"], "answerText": "Twelve"}
            ]
        },
        headers=_as(env, slug),
    )
    assert saved.status_code == 200, saved.text
    return entry_id


def _read(client, env, questionnaire_id: str, slug: str = "lead", *, retired: bool = False) -> dict:
    query = "?includeRetired=true" if retired else ""
    response = client.get(f"/api/questionnaires/{questionnaire_id}{query}", headers=_as(env, slug))
    assert response.status_code == 200, response.text
    return response.json()


def test_the_copy_arrives_with_no_sitting_and_no_answer(client, env):
    source_workshop = _workshop(client, env, f"Fieldwork source {env['stamp']}")
    target_workshop = _workshop(client, env, f"Fieldwork target {env['stamp']}")
    source = _questionnaire(
        client, env, f"Answered survey {env['stamp']}", workshop_id=source_workshop
    )
    respondent = f"Ramesh {env['stamp']}"
    _answered_sitting(client, env, source, respondent=respondent)

    before = _read(client, env, source["id"])
    assert len(before["entries"]) == 1
    assert before["entries"][0]["respondentName"] == respondent
    assert [a["answerText"] for a in before["entries"][0]["answers"]] == ["Twelve"]

    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": target_workshop},
        headers=_as(env, "lead"),
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    copy_id = payload["questionnaire"]["id"]

    assert payload["questionnaire"]["entries"] == [], "a sitting came across with the questions"
    assert payload["report"]["entriesCreated"] == 0
    assert payload["report"]["answersImported"] == 0

    assert _read(client, env, copy_id)["entries"] == []

    workbook = client.get(f"/api/questionnaires/{copy_id}/xlsx", headers=_as(env, "lead"))
    assert workbook.status_code == 200, workbook.text
    assert respondent.encode() not in workbook.content

    assert len(_read(client, env, source["id"])["entries"]) == 1


def test_the_targets_report_annexure_names_no_respondent_from_the_source(client, env):
    source_workshop = _workshop(client, env, f"Annexure source {env['stamp']}")
    target_workshop = _workshop(client, env, f"Annexure target {env['stamp']}")
    source = _questionnaire(
        client, env, f"Annexure survey {env['stamp']}", workshop_id=source_workshop
    )
    respondent = f"Annexure respondent {env['stamp']}"
    _answered_sitting(client, env, source, respondent=respondent)

    reused = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": target_workshop},
        headers=_as(env, "lead"),
    )
    assert reused.status_code == 201, reused.text

    preview = client.get(
        f"/api/design-workshops/{target_workshop}/report/preview", headers=_as(env, "lead")
    )
    assert preview.status_code == 200, preview.text
    assert respondent not in preview.text, "the source's respondent printed in the target's report"

    own = client.get(
        f"/api/design-workshops/{source_workshop}/report/preview", headers=_as(env, "lead")
    )
    assert own.status_code == 200, own.text
    assert respondent in own.text


def test_reuse_into_a_workshop_the_account_cannot_write_to_is_refused(client, env):
    target_workshop = _workshop(client, env, f"Closed workshop {env['stamp']}")
    source = _questionnaire(client, env, f"Open instrument {env['stamp']}")

    assert (
        client.get(
            f"/api/design-workshops/{target_workshop}", headers=_as(env, "outsider")
        ).status_code
        == 404
    )

    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": target_workshop, "title": f"Injected form {env['stamp']}"},
        headers=_as(env, "outsider"),
    )
    assert response.status_code == 404, response.text

    attached = client.get(
        f"/api/questionnaires?designWorkshopId={target_workshop}", headers=_as(env, "lead")
    )
    assert attached.status_code == 200, attached.text
    assert attached.json()["total"] == 0

    mine = client.get("/api/questionnaires?mineOnly=true", headers=_as(env, "outsider"))
    assert mine.status_code == 200, mine.text
    assert f"Injected form {env['stamp']}" not in [row["title"] for row in mine.json()["items"]]


def test_editing_the_copy_leaves_the_original_alone(client, env):
    source_workshop = _workshop(client, env, f"Independent source {env['stamp']}")
    target_workshop = _workshop(client, env, f"Independent target {env['stamp']}")
    source = _questionnaire(
        client, env, f"Independent survey {env['stamp']}", workshop_id=source_workshop
    )
    _answered_sitting(client, env, source, respondent=f"Independent respondent {env['stamp']}")
    source_before = _read(client, env, source["id"], retired=True)

    reused = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": target_workshop},
        headers=_as(env, "lead"),
    )
    assert reused.status_code == 201, reused.text
    copy = reused.json()["questionnaire"]
    copy_id = copy["id"]

    first = copy["sections"][0]["questions"][0]
    assert first["hasAnswers"] is False, "the copy inherited an answer, which is the other bug"
    plain = client.patch(
        f"/api/questionnaires/{copy_id}/questions/{first['id']}",
        json={"prompt": "How many looms are in the shed?"},
        headers=_as(env, "lead"),
    )
    assert plain.status_code == 200, plain.text
    assert plain.json()["action"] == "updated"

    copy_form = _read(client, env, copy_id)
    second = copy_form["sections"][0]["questions"][1]
    entry = client.post(
        f"/api/questionnaires/{copy_id}/entries",
        json={"respondentName": f"Copy respondent {env['stamp']}"},
        headers=_as(env, "lead"),
    )
    assert entry.status_code == 201, entry.text
    saved = client.put(
        f"/api/questionnaires/{copy_id}/entries/{entry.json()['id']}/answers",
        json={"answers": [{"questionId": second["id"], "answerText": "Forty years"}]},
        headers=_as(env, "lead"),
    )
    assert saved.status_code == 200, saved.text
    superseded = client.patch(
        f"/api/questionnaires/{copy_id}/questions/{second['id']}",
        json={"prompt": "In which year was the oldest loom built?"},
        headers=_as(env, "lead"),
    )
    assert superseded.status_code == 200, superseded.text
    assert superseded.json()["action"] == "superseded", "the fixture did not exercise the supersede"

    third = _read(client, env, copy_id)["sections"][1]["questions"][0]
    retired = client.delete(
        f"/api/questionnaires/{copy_id}/questions/{third['id']}", headers=_as(env, "admin")
    )
    assert retired.status_code == 200, retired.text

    source_after = _read(client, env, source["id"], retired=True)
    assert _prompts(source_after) == _prompts(source_before), "an edit to the copy reached the source"
    assert source_after["version"] == source_before["version"]
    assert [
        (q["isActive"], q["retiredAt"], q["supersededById"])
        for s in source_after["sections"]
        for q in s["questions"]
    ] == [
        (q["isActive"], q["retiredAt"], q["supersededById"])
        for s in source_before["sections"]
        for q in s["questions"]
    ]
    assert len(source_after["entries"]) == 1
    assert [a["answerText"] for a in source_after["entries"][0]["answers"]] == ["Twelve"]


def test_editing_the_original_leaves_the_copy_alone(client, env):
    workshop = _workshop(client, env, f"Reverse workshop {env['stamp']}")
    source = _questionnaire(
        client, env, f"Reverse survey {env['stamp']}", workshop_id=workshop
    )
    _answered_sitting(client, env, source, respondent=f"Reverse respondent {env['stamp']}")

    reused = client.post(
        f"/api/questionnaires/{source['id']}/reuse", json={}, headers=_as(env, "lead")
    )
    assert reused.status_code == 201, reused.text
    copy_before = _read(client, env, reused.json()["questionnaire"]["id"], retired=True)

    answered = source["sections"][0]["questions"][0]["id"]
    superseded = client.patch(
        f"/api/questionnaires/{source['id']}/questions/{answered}",
        json={"prompt": "How many looms are in use this season?"},
        headers=_as(env, "lead"),
    )
    assert superseded.status_code == 200, superseded.text
    assert superseded.json()["action"] == "superseded", "the fixture did not exercise the supersede"

    copy_after = _read(client, env, copy_before["id"], retired=True)
    assert _prompts(copy_after) == _prompts(copy_before), "an edit to the source reached the copy"
    assert copy_after["version"] == copy_before["version"] == 1
    assert all(
        q["isActive"] and q["retiredAt"] is None and q["supersededById"] is None
        for s in copy_after["sections"]
        for q in s["questions"]
    )


def test_a_target_that_does_not_exist_is_a_404_and_writes_nothing(client, env):
    source = _questionnaire(client, env, f"Ghost source {env['stamp']}")
    title = f"Into a ghost {env['stamp']}"

    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": "ckzzzzzzzzzzzzzzzzzzzzzzz", "title": title},
        headers=_as(env, "lead"),
    )
    assert response.status_code == 404, response.text
    assert title not in _titles_owned_by(client, env), "an orphan survived the refusal"


def test_a_soft_deleted_target_is_a_409_and_writes_nothing(client, env):
    target = _workshop(client, env, f"Doomed target {env['stamp']}")
    source = _questionnaire(client, env, f"Doomed source {env['stamp']}")
    title = f"Into a deleted workshop {env['stamp']}"

    gone = client.delete(f"/api/design-workshops/{target}", headers=_as(env, "admin"))
    assert gone.status_code == 204, gone.text

    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": target, "title": title},
        headers=_as(env, "lead"),
    )
    assert response.status_code == 409, response.text
    assert title not in _titles_owned_by(client, env), "an orphan survived the refusal"


def test_a_failure_part_way_through_leaves_no_half_copy(client, env, monkeypatch):
    from prisma.actions import QuestionnaireFormQuestionActions

    workshop = _workshop(client, env, f"Half-copy workshop {env['stamp']}")
    source = _questionnaire(client, env, f"Half-copy source {env['stamp']}")
    title = f"Half-copy attempt {env['stamp']}"

    async def _boom(self, *args, **kwargs):  # noqa: ANN001 - mirrors create_many
        raise RuntimeError("the questions could not be written")

    monkeypatch.setattr(QuestionnaireFormQuestionActions, "create_many", _boom)

    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": workshop, "title": title},
        headers=_as(env, "lead"),
    )
    assert response.status_code == 500, response.text

    assert title not in _titles_owned_by(client, env), "a half-written copy was committed"
    attached = client.get(
        f"/api/questionnaires?designWorkshopId={workshop}&activeOnly=false", headers=_as(env, "lead")
    )
    assert attached.status_code == 200, attached.text
    assert attached.json()["total"] == 0, "a half-written copy is attached to the target workshop"


def test_a_source_the_caller_cannot_even_see_carries_no_fieldwork_across(client, env):
    hidden = _workshop(client, env, f"Hidden workshop {env['stamp']}")
    source = _questionnaire(client, env, f"Hidden instrument {env['stamp']}", workshop_id=hidden)
    _answered_sitting(client, env, source, respondent=f"Hidden respondent {env['stamp']}")

    assert (
        client.get(f"/api/design-workshops/{hidden}", headers=_as(env, "outsider")).status_code == 404
    ), "the premise failed: the outsider can see the source's workshop"

    own = _workshop(client, env, f"Outsider workshop {env['stamp']}", slug="outsider")
    response = client.post(
        f"/api/questionnaires/{source['id']}/reuse",
        json={"designWorkshopId": own, "title": f"Lifted instrument {env['stamp']}"},
        headers=_as(env, "outsider"),
    )
    assert response.status_code == 201, response.text
    copy = _read(client, env, response.json()["questionnaire"]["id"], slug="outsider", retired=True)

    assert len(_prompts(copy)) == 3, "the instrument did not come across"
    assert copy["entries"] == [], "a sitting came across with the questions"
    assert response.json()["report"]["entriesCreated"] == 0
    assert response.json()["report"]["answersImported"] == 0
