from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.api.routes import answer_drafts as routes

pytestmark = pytest.mark.anyio

@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


def _match(row: dict[str, Any], where: dict[str, Any]) -> bool:
    for key, want in where.items():
        if key == "interviewId_questionId":
            if row.get("interviewId") != want["interviewId"] or row.get("questionId") != want["questionId"]:
                return False
            continue
        have = row.get(key)
        if isinstance(want, dict):
            if "in" in want and have not in want["in"]:
                return False
            if "not" in want and have == want["not"]:
                return False
        elif have != want:
            return False
    return True


class Table:
    def __init__(self, rows=None):
        self.rows = [dict(r) for r in rows or []]

    async def find_unique(self, where, include=None):
        hit = next((r for r in self.rows if _match(r, where)), None)
        return SimpleNamespace(**hit) if hit else None

    async def find_many(self, where=None, order=None):
        return [SimpleNamespace(**r) for r in self.rows if _match(r, where or {})]

    async def create(self, data):
        row = {"id": f"r{len(self.rows) + 1}", **data}
        self.rows.append(row)
        return SimpleNamespace(**row)

    async def update(self, where, data):
        for row in self.rows:
            if _match(row, where):
                row.update(data)
                return SimpleNamespace(**row)
        raise AssertionError(where)

    async def upsert(self, where, data):
        for row in self.rows:
            if _match(row, where):
                row.update(data["update"])
                return SimpleNamespace(**row)
        return await self.create(data["create"])

    async def update_many(self, where, data):
        n = 0
        for row in self.rows:
            if _match(row, where):
                row.update(data)
                n += 1
        return n

    find_first = find_unique


class FakeDb(SimpleNamespace):
    def tx(self):
        db = self

        class _Tx:
            async def __aenter__(self):
                self.copy = SimpleNamespace(
                    **{
                        name: Table([dict(r) for r in table.rows])
                        for name, table in vars(db).items()
                        if isinstance(table, Table)
                    }
                )
                return self.copy

            async def __aexit__(self, kind, _value, _tb):
                if kind is None:
                    for name, table in vars(self.copy).items():
                        getattr(db, name).rows = table.rows
                return False

        return _Tx()


@pytest.fixture
def world(monkeypatch):
    fake = FakeDb(
        questionnaireinterview=Table([{"id": "i1", "createdById": "u1", "designWorkshopId": None}]),
        questionnairesection=Table([{"id": "s1", "code": "A", "isActive": True}]),
        questionnairequestion=Table(
            [
                {"id": "q1", "sectionId": "s1", "isActive": True, "prompt": "History?", "sortOrder": 1},
                {"id": "q2", "sectionId": "s1", "isActive": True, "prompt": "Teacher?", "sortOrder": 2},
                {"id": "q3", "sectionId": "s1", "isActive": True, "prompt": "Answered already", "sortOrder": 3},
            ]
        ),
        questionnaireresponse=Table(
            [{"id": "resp3", "interviewId": "i1", "questionId": "q3", "answerText": "A person's words"}]
        ),
        questionnaireanswerdraft=Table(),
        mediafile=Table(
            [{"id": "m1", "questionnaireInterviewId": "i1", "transcriptText": "We learned from my mother.", "originalFilename": "a.webm",
              "uploadedById": "u1"}]
        ),
    )
    monkeypatch.setattr(routes, "db", fake)
    monkeypatch.setattr(routes, "get_settings", lambda: SimpleNamespace(ai_answer_drafts_enabled=True))
    from app.services import records

    async def own_uploads(viewer):
        return {viewer.id}, frozenset()

    monkeypatch.setattr(records, "media_url_scope", own_uploads)

    async def may_edit(*_a, **_k):
        return True

    async def required(model, record_id):
        row = await model.find_unique(where={"id": record_id})
        if row is None:
            raise HTTPException(status_code=404, detail="Record not found")
        return row

    monkeypatch.setattr(routes, "may_edit_interview", may_edit)

    async def read_all(_user, *_a, **_k):
        return {}

    monkeypatch.setattr(routes, "viewable_where", read_all)
    monkeypatch.setattr(routes, "require_live_record", required)

    async def not_a_post_holder(*_a, **_k):
        return None

    monkeypatch.setattr(routes, "assert_may_write_a_record_filed_under", not_a_post_holder)
    asked: list[Any] = []

    async def fake_draft(questions, transcript, settings, *, user_id):
        asked.append((questions, transcript))
        return {1: "Since my grandfather", 2: "My mother"}, "anthropic", "claude-sonnet-5-5"

    monkeypatch.setattr(routes.ad, "draft_answers", fake_draft)
    from consent_store_fakes import LedgerDb

    monkeypatch.setattr(routes.dictation_consent, "db", LedgerDb())
    return SimpleNamespace(db=fake, asked=asked)


USER = SimpleNamespace(id="u1", role="RESEARCHER")


async def test_everything_is_404_while_off(world, monkeypatch):
    monkeypatch.setattr(routes, "get_settings", lambda: SimpleNamespace(ai_answer_drafts_enabled=False))
    with pytest.raises(HTTPException) as exc:
        await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    assert exc.value.status_code == 404


async def test_drafting_asks_only_unanswered_questions_and_writes_no_answer(world):
    out = await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    questions, transcript = world.asked[0]
    assert [prompt for _, prompt in questions] == ["History?", "Teacher?"]
    assert transcript == "We learned from my mother."
    assert out["drafted"] == 2 and out["asked"] == 2
    drafts = world.db.questionnaireanswerdraft.rows
    assert {d["questionId"] for d in drafts} == {"q1", "q2"}
    assert all(d["status"] == "PENDING" and d["model"] == "claude-sonnet-5-5" for d in drafts)
    assert [r["questionId"] for r in world.db.questionnaireresponse.rows] == ["q3"]


async def test_an_answer_typed_since_the_draft_is_never_overwritten(world):
    await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    world.db.questionnaireresponse.rows.append(
        {"id": "resp1", "interviewId": "i1", "questionId": "q1", "answerText": "Typed meanwhile"}
    )
    out = await routes.accept_section(
        "i1", routes.AcceptIn(sectionId="s1", answers=[routes.AcceptedAnswer(questionId="q1", answerText="x")]), USER
    )
    assert out["skipped"] == 1
    assert next(r for r in world.db.questionnaireresponse.rows if r["questionId"] == "q1")["answerText"] == "Typed meanwhile"


async def test_no_transcript_is_a_422_and_a_stranger_is_refused(world, monkeypatch):
    with pytest.raises(HTTPException) as exc:
        await routes.draft_section("i1", routes.DraftIn(sectionId="s1", transcript="   "), USER)
    assert exc.value.status_code == 422

    async def no(*_a, **_k):
        return False

    monkeypatch.setattr(routes, "may_edit_interview", no)
    with pytest.raises(HTTPException) as exc:
        await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    assert exc.value.status_code == 403


async def test_only_someone_who_may_edit_reads_the_drafts(world, monkeypatch):
    await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    mine = await routes.list_drafts("i1", USER)
    assert mine["mayDraft"] is True and len(mine["items"]) == 2
    assert mine["transcripts"] == [{"id": "m1", "name": "a.webm"}]

    async def no(*_a, **_k):
        return False

    monkeypatch.setattr(routes, "may_edit_interview", no)
    theirs = await routes.list_drafts("i1", SimpleNamespace(id="u9", role="RESEARCHER"))
    assert theirs == {"items": [], "transcripts": [], "mayDraft": False}
    with pytest.raises(HTTPException) as exc:
        await routes.list_drafts("nope", USER)
    assert exc.value.status_code == 404


async def test_a_half_failed_accept_writes_nothing(world, monkeypatch):
    await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m1"), USER)
    calls = {"n": 0}
    original = Table.create

    async def flaky(self, data):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("connection dropped")
        return await original(self, data)

    monkeypatch.setattr(Table, "create", flaky)
    with pytest.raises(RuntimeError):
        await routes.accept_section(
            "i1",
            routes.AcceptIn(
                sectionId="s1",
                answers=[
                    routes.AcceptedAnswer(questionId="q1", answerText="Since my grandfather"),
                    routes.AcceptedAnswer(questionId="q2", answerText="My mother"),
                ],
            ),
            USER,
        )
    assert [r["questionId"] for r in world.db.questionnaireresponse.rows] == ["q3"]
    assert {d["status"] for d in world.db.questionnaireanswerdraft.rows} == {"PENDING"}


async def test_drafting_refuses_a_recording_whose_transcript_the_editor_may_not_read(world):
    world.db.mediafile.rows.append(
        {"id": "m2", "questionnaireInterviewId": "i1", "transcriptText": "A co-researcher's private words.",
         "originalFilename": "b.webm", "uploadedById": "u2"}
    )
    with pytest.raises(HTTPException) as exc:
        await routes.draft_section("i1", routes.DraftIn(sectionId="s1", mediaId="m2"), USER)
    assert exc.value.status_code == 404
    assert world.asked == []
    listed = await routes.list_drafts("i1", USER)
    assert {"id": "m2", "name": "b.webm"} not in listed["transcripts"]
