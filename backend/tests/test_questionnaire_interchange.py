import html
import os
import uuid
import zipfile
from io import BytesIO
from typing import Any

import pytest

from app.core.db import db
from app.core.security import create_access_token
from app.services.questionnaire_xlsx import (
    build_question_set_workbook,
    build_questionnaire_workbook,
)

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

ANSWERED_FORM = [
    {
        "code": "CRAFT",
        "title": "About the craft",
        "questions": [
            {
                "id": "q-looms",
                "prompt": "How many looms do you own?",
                "helpText": "Count working looms only",
                "isRequired": True,
                "answers": {"Ramesh Devi": "12"},
                "answerNotes": {"Ramesh Devi": "answered through a translator"},
            },
            {"id": "q-taught", "prompt": "Who taught you?", "isRequired": False, "answers": {}},
        ],
    },
    {
        "code": "MAT",
        "title": "Materials",
        "questions": [
            {
                "id": "q-yarn",
                "prompt": "Where do you buy your yarn?",
                "isRequired": True,
                "answers": {"Ramesh Devi": "Panipat mandi"},
            }
        ],
    },
]


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _every_string_in(payload: bytes) -> str:
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        return "\n".join(
            html.unescape(archive.read(name).decode("utf-8", "replace"))
            for name in archive.namelist()
        )


def _question_set_of(sections: list[dict[str, Any]]) -> bytes:
    return build_question_set_workbook(
        title="Loom study",
        description="Weaving cluster survey",
        sections=[
            {
                "code": section["code"],
                "title": section["title"],
                "questions": [
                    {
                        "id": "",
                        "prompt": q["prompt"],
                        "helpText": q.get("helpText"),
                        "isRequired": q.get("isRequired", False),
                        "answers": {},
                        "answerNotes": {},
                    }
                    for q in section["questions"]
                ],
            }
            for section in sections
        ],
        source_title="Loom study",
        shared_by="A Designer",
        exported_on="2026-08-16",
    )


def test_a_question_set_carries_no_answers_and_no_respondent_names_anywhere_in_the_file():
    payload = _question_set_of(ANSWERED_FORM)
    text = _every_string_in(payload)

    assert "Ramesh Devi" not in text, "a respondent's name reached a file advertised as carrying none"
    assert "Panipat mandi" not in text, "a recorded answer reached the questions-only export"
    assert "answered through a translator" not in text, "an interviewer's note on an answer got out"

    assert "How many looms do you own?" in text
    assert "Count working looms only" in text


@pytest.fixture(scope="module")
async def world():
    if not _LOCAL:
        pytest.skip("needs a local database")
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    people: dict[str, Any] = {}
    await db.connect()
    try:
        for slug, role, name in (
            ("owner", "DESIGNER", "Questionnaire Owner"),
            ("receiver", "DESIGNER", "Receiving Designer"),
            ("admin", "ADMIN", "Interchange Admin"),
        ):
            people[slug] = await db.user.create(
                data={
                    "email": f"qi-{slug}-{stamp}@example.org",
                    "name": name,
                    "role": role,
                }
            )
    finally:
        await db.disconnect()
    with TestClient(app) as client:
        yield {"client": client, "people": people, "stamp": stamp}


@pytest.fixture
def client(world):
    return world["client"]


def _headers(world: dict[str, Any], slug: str = "owner") -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=world['people'][slug].id)}"}


def _upload(client: Any, world: dict[str, Any], payload: bytes, slug: str = "owner", name: str = "form.xlsx") -> Any:
    return client.post(
        "/api/questionnaires/upload",
        files={"file": (name, payload, XLSX_MIME)},
        headers=_headers(world, slug),
    )


def _questions(form: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {q["prompt"]: q for section in form["sections"] for q in section["questions"]}


def _hand_typed_workbook(title: str, *, with_answers: bool) -> bytes:
    answers = {"Ramesh Devi": "12"} if with_answers else {}
    return build_questionnaire_workbook(
        title=title,
        description=None,
        questionnaire_id="",
        version=1,
        sections=[
            {
                "code": "CRAFT",
                "title": "About the craft",
                "questions": [
                    {"id": "", "prompt": "How many looms do you own?", "answers": answers},
                    {"id": "", "prompt": "Who taught you?", "answers": {}},
                ],
            }
        ],
        entry_labels=["Ramesh Devi"] if with_answers else [],
    )


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_the_question_set_is_open_to_any_designer_while_the_full_workbook_is_not(client, world):
    created = _upload(client, world, _hand_typed_workbook(f"Shared {world['stamp']}", with_answers=True))
    assert created.status_code == 201, created.text
    questionnaire_id = created.json()["questionnaire"]["id"]

    refused = client.get(
        f"/api/questionnaires/{questionnaire_id}/xlsx", headers=_headers(world, "receiver")
    )
    assert refused.status_code == 403, refused.text
    assert "question set" in refused.json()["detail"]

    allowed = client.get(
        f"/api/questionnaires/{questionnaire_id}/question-set.xlsx",
        headers=_headers(world, "receiver"),
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.headers["content-type"].startswith(XLSX_MIME)
    assert "_Questions.xlsx" in allowed.headers["content-disposition"]


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_the_question_set_served_by_the_api_carries_no_recorded_answer(client, world):
    created = _upload(client, world, _hand_typed_workbook(f"Served {world['stamp']}", with_answers=True))
    assert created.status_code == 201, created.text
    form = created.json()["questionnaire"]
    assert len(form["entries"]) == 1, "the fixture must actually have a sitting, or this proves nothing"

    served = client.get(
        f"/api/questionnaires/{form['id']}/question-set.xlsx", headers=_headers(world, "receiver")
    )
    assert served.status_code == 200, served.text
    text = _every_string_in(served.content)
    assert "Ramesh Devi" not in text
    assert "How many looms do you own?" in text


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_uploading_someone_elses_full_workbook_never_records_their_answers_as_yours(
    client, world
):
    owner_upload = _upload(
        client, world, _hand_typed_workbook(f"Owned {world['stamp']}", with_answers=True)
    )
    assert owner_upload.status_code == 201, owner_upload.text
    owners_form = owner_upload.json()["questionnaire"]
    assert len(owners_form["entries"]) == 1
    assert owners_form["entries"][0]["respondentName"] == "Ramesh Devi"

    full = client.get(f"/api/questionnaires/{owners_form['id']}/xlsx", headers=_headers(world))
    assert full.status_code == 200, full.text
    assert "Ramesh Devi" in _every_string_in(full.content), (
        "the fixture must genuinely carry the respondent, or the theft this test is about cannot "
        "happen and the assertions below are vacuous"
    )

    stolen = _upload(client, world, full.content, slug="receiver", name="someone-elses.xlsx")
    assert stolen.status_code == 201, stolen.text
    body = stolen.json()
    form = body["questionnaire"]

    assert form["entries"] == [], (
        "the sender's sitting was recorded against the uploader's brand-new questionnaire — this is "
        "the defect: somebody else's respondent, answers and interview, now attributed to whoever "
        "opened the file"
    )
    assert body["report"]["entriesCreated"] == 0
    assert body["report"]["answersImported"] == 0
    assert body["report"]["answersSkipped"] >= 1

    provenance = body["report"]["provenance"]
    assert provenance is not None, "the uploader must be told; silence is what made this invisible"
    assert provenance["action"] == "answersNotImported"
    assert provenance["sourceQuestionnaireId"] == owners_form["id"]
    assert "already recorded" in provenance["reason"]
    assert any(p["reason"] == provenance["reason"] for p in body["report"]["problems"])

    assert _questions(form).keys() == {"How many looms do you own?", "Who taught you?"}

    still = client.get(f"/api/questionnaires/{owners_form['id']}", headers=_headers(world)).json()
    assert len(still["entries"]) == 1
    assert still["entries"][0]["createdById"] == world["people"]["owner"].id


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_a_workbook_whose_details_sheet_was_deleted_still_gives_its_answers_away_to_nobody(
    client, world
):
    copied_sheet = build_questionnaire_workbook(
        title=f"Copied sheet {world['stamp']}",
        description=None,
        questionnaire_id="",
        version=1,
        sections=[
            {
                "code": "CRAFT",
                "title": "About the craft",
                "questions": [
                    {
                        "id": "ckzz0000somebodyelses0001",
                        "prompt": "How many looms do you own?",
                        "answers": {"Ramesh Devi": "12"},
                    }
                ],
            }
        ],
        entry_labels=["Ramesh Devi"],
    )
    received = _upload(client, world, copied_sheet, slug="receiver", name="copied.xlsx")
    assert received.status_code == 201, received.text
    body = received.json()

    assert body["questionnaire"]["entries"] == []
    assert body["report"]["answersSkipped"] == 1
    provenance = body["report"]["provenance"]
    assert provenance["action"] == "answersNotImported"
    assert provenance["sourceQuestionnaireId"] is None
    assert "Question ID column" in provenance["reason"]


_DEFAULT_QUESTIONS = {
    "How many looms do you own?": "12",
    "Who taught you?": None,
    "What does a kilo of yarn cost?": "Rs 240",
    "Where do you buy your yarn?": "Panipat",
}


@pytest.fixture(scope="module")
async def default_questionnaire(world):
    if not _LOCAL:
        pytest.skip("needs a local database")
    from prisma import Prisma

    client = world["client"]
    stamp = world["stamp"]
    headers = _headers(world, "admin")

    section = client.post(
        "/api/questionnaire/sections",
        json={"code": f"ZQI{stamp[:5].upper()}", "title": f"Interchange rule {stamp}"},
        headers=headers,
    )
    assert section.status_code == 201, section.text
    section_id = section.json()["id"]

    made: dict[str, str] = {}
    for prompt in _DEFAULT_QUESTIONS:
        question = client.post(
            "/api/questionnaire/questions",
            json={"sectionId": section_id, "prompt": prompt},
            headers=headers,
        )
        assert question.status_code == 201, question.text
        made[prompt] = question.json()["id"]

    own = Prisma()
    await own.connect()
    try:
        interview = await own.questionnaireinterview.create(
            data={
                "title": f"Interchange interview {stamp}",
                "createdById": world["people"]["admin"].id,
            }
        )
        for prompt, answer in _DEFAULT_QUESTIONS.items():
            if answer is None:
                continue
            await own.questionnaireresponse.create(
                data={
                    "interviewId": interview.id,
                    "questionId": made[prompt],
                    "answerText": answer,
                    "answeredById": world["people"]["admin"].id,
                }
            )
    finally:
        await own.disconnect()

    yield {"sectionId": section_id, "questions": made, "interviewId": interview.id}

    cleanup = Prisma()
    await cleanup.connect()
    try:
        await cleanup.questionnairesection.update(
            where={"id": section_id}, data={"isActive": False}
        )
        await cleanup.questionnairequestion.update_many(
            where={"sectionId": section_id}, data={"isActive": False}
        )
    finally:
        await cleanup.disconnect()


def _global_question(client: Any, world: dict[str, Any], question_id: str) -> dict[str, Any] | None:
    sections = client.get(
        "/api/questionnaire/sections?activeOnly=false", headers=_headers(world, "admin")
    )
    assert sections.status_code == 200, sections.text
    for section in sections.json():
        for question in section["questions"]:
            if question["id"] == question_id:
                return question
    return None


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_rewording_an_answered_default_question_supersedes_it_instead_of_overwriting_it(
    client, world, default_questionnaire
):
    original_id = default_questionnaire["questions"]["How many looms do you own?"]

    reworded = client.patch(
        f"/api/questionnaire/questions/{original_id}",
        json={"prompt": "How many weavers work with you?"},
        headers=_headers(world, "admin"),
    )
    assert reworded.status_code == 200, reworded.text
    body = reworded.json()

    assert body["action"] == "superseded", (
        "the prompt was written straight over the old one — every answer already recorded now reads "
        "as an answer to a question nobody was ever asked"
    )
    assert body["id"] != original_id, "the replacement must be a NEW row, not the answered one"
    assert body["prompt"] == "How many weavers work with you?"
    assert body["supersededQuestionId"] == original_id
    assert body["isActive"] is True
    assert body["sectionId"] == default_questionnaire["sectionId"]

    retired = _global_question(client, world, original_id)
    assert retired is not None, "the original was deleted; its nineteen answers would be orphaned"
    assert retired["prompt"] == "How many looms do you own?"
    assert retired["isActive"] is False
    assert retired["retiredAt"] is not None
    assert retired["supersededById"] == body["id"], (
        "without the link this is indistinguishable from somebody deleting one question and adding "
        "another, which loses the fact that a correction happened at all"
    )

    from prisma import Prisma

    own = Prisma()
    await own.connect()
    try:
        rows = await own.questionnaireresponse.find_many(
            where={"interviewId": default_questionnaire["interviewId"]}
        )
        by_question = {r.questionId: r.answerText for r in rows}
        assert by_question.get(original_id) == "12"
        assert body["id"] not in by_question, (
            "the answer followed the new wording; twelve looms just became twelve weavers"
        )
    finally:
        await own.disconnect()


@pytest.mark.skipif(not _LOCAL, reason="needs a LOCAL database")
@pytest.mark.anyio
async def test_a_default_question_that_was_already_superseded_refuses_a_second_reword(
    client, world, default_questionnaire
):
    original_id = default_questionnaire["questions"]["Where do you buy your yarn?"]

    first = client.patch(
        f"/api/questionnaire/questions/{original_id}",
        json={"prompt": "Where do you buy your cotton?"},
        headers=_headers(world, "admin"),
    )
    assert first.status_code == 200, first.text
    assert first.json()["action"] == "superseded"
    replacement_id = first.json()["id"]

    refused = client.patch(
        f"/api/questionnaire/questions/{original_id}",
        json={"prompt": "Where do you buy your silk?"},
        headers=_headers(world, "admin"),
    )
    assert refused.status_code == 409, refused.text
    assert "replaced by a newer one" in refused.json()["detail"]

    unchanged = _global_question(client, world, original_id)
    assert unchanged["prompt"] == "Where do you buy your yarn?"
    assert unchanged["supersededById"] == replacement_id, "the existing link survived the refusal"

    onward = client.patch(
        f"/api/questionnaire/questions/{replacement_id}",
        json={"prompt": "Where do you buy your silk?"},
        headers=_headers(world, "admin"),
    )
    assert onward.status_code == 200, onward.text
    assert onward.json()["action"] == "updated"
    assert onward.json()["id"] == replacement_id
