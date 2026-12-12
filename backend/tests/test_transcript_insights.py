from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from transcript_insights_fakes import FakeDb, Row

from app.ai_features import Capability
from app.ai_features.settings import build_settings
from app.services import dictation_consent, transcript_insights as ti
from app.services.dictation_consent import SendDecision, SendVerdict

ENGLISH = (
    "We do dabu printing in our village.\n\nThe mud is soaked overnight. The price is two hundred "
    "rupees."
)
REFUSAL = dictation_consent.gate_refusal(
    dictation_consent.DictationConsent.REFUSED, dictation_consent.INSIGHTS
)


def summary_reply(language: str = "hi", quotes: list[dict[str, Any]] | None = None) -> str:
    return json.dumps(
        {
            "primaryLanguage": language,
            "summary": [
                "Dabu printing is done in the village.",
                "Mud is soaked overnight.",
                "The price is 200 rupees.",
            ],
            "quotes": quotes
            if quotes is not None
            else [
                {
                    "original": "मिट्टी रात भर भिगोई जाती है।",
                    "english": "The mud is soaked overnight.",
                    "speaker": "Artisan",
                }
            ],
        },
        ensure_ascii=False,
    )


async def _noop(*_a: Any, **_k: Any) -> int:
    return 0


@pytest.fixture
def fake(monkeypatch):
    db = FakeDb()
    from app.api.routes import transcript_insights as routes
    from app.services import ai_verb_cap, design_workshop_posts, media_queue

    for module in (ti, media_queue, routes):
        monkeypatch.setattr(module, "db", db)
    monkeypatch.setattr(ti, "enabled", lambda: True)
    monkeypatch.setattr(
        ti,
        "get_settings",
        lambda: SimpleNamespace(media_queue_job_max_attempts=3, openai_chat_model="gpt-6-luna"),
    )
    db.consent = SendVerdict(SendDecision.NOT_WORKSHOP_MATERIAL)

    async def verdict(_media, **kwargs):
        db.consent_sends = [*getattr(db, "consent_sends", []), kwargs.get("send")]
        return db.consent

    monkeypatch.setattr(dictation_consent, "transcription_verdict", verdict)
    db.scope = (None, frozenset())

    async def scope(_viewer):
        return db.scope

    from app.services import records

    monkeypatch.setattr(records, "media_url_scope", scope)
    monkeypatch.setattr(design_workshop_posts, "refuse_a_holders_media_write", _noop)
    db.spent = []

    async def spend(user_id, day, verb):
        db.spent.append((user_id, verb))

    db.cap = SimpleNamespace(limit=None, used=0)

    async def load_allowance(_user_id, **_k):
        return ai_verb_cap.VerbAllowance(day="2026-10-18", limit=db.cap.limit, used=db.cap.used)

    monkeypatch.setattr(ai_verb_cap, "spend", spend)
    monkeypatch.setattr(ai_verb_cap, "load_allowance", load_allowance)
    return db


@pytest.fixture
def provider(monkeypatch):
    from app.services import ai

    state = SimpleNamespace(calls=[], replies=[], fail_on={}, unavailable=False)

    async def run_chat_verb(*, what, system, user, settings, temperature, task, user_id=None):
        state.calls.append((task, user_id, temperature))
        index = len(state.calls)
        if state.unavailable:
            return {
                "available": False,
                "status": "UNAVAILABLE",
                "text": None,
                "message": f"{what} isn't available right now.",
            }
        if index in state.fail_on:
            return {"available": True, "status": "FAILED", "text": None,
                    "message": f"{what} failed: {state.fail_on[index]}. Nothing was changed."}
        text = state.replies.pop(0) if state.replies else "Translated."
        return {"available": True, "status": "COMPLETED", "text": text, "provider": "anthropic",
                "model": "claude-sonnet-5-5", "responseModel": "claude-sonnet-5-5-20261015"}

    monkeypatch.setattr(ai, "_run_chat_verb", run_chat_verb)
    return state


def test_the_capability_is_off_by_default():
    settings = build_settings({})
    assert settings.capability_enabled(Capability.TRANSCRIPT_INSIGHTS) is False
    assert settings.transcript_insights_provider == "auto"
    assert settings.transcript_insights_max_translate_chars == 96_000


def test_a_non_verbatim_quote_is_dropped_and_a_verbatim_one_survives_whitespace_and_case():
    reply = summary_reply(
        "en",
        quotes=[
            {"original": "the MUD is   soaked overnight.", "english": "x", "speaker": None},
            {"original": "We always use indigo from Jaipur.", "english": "x", "speaker": None},
        ],
    )
    parsed = ti.parse_insight(reply, [ENGLISH])
    assert [q["original"] for q in parsed["quotes"]] == ["the MUD is   soaked overnight."]


def _completed_transcription(fake, media, text=ENGLISH):
    from app.services import media_queue

    job = Row(id="job_t", mediaFileId=media.id, jobType="TRANSCRIPTION")
    fake.mediaprocessingjob.rows.append(
        Row(id="job_t", mediaFileId=media.id, jobType="TRANSCRIPTION", status="PROCESSING",
            attempts=1, maxAttempts=3)
    )
    asyncio.run(
        media_queue._apply_transcription_result(job, {"status": "COMPLETED", "text": text})
    )


def _insight_jobs(fake, media_id=None):
    return [
        j for j in fake.mediaprocessingjob.rows
        if j.jobType == "TRANSCRIPT_INSIGHTS" and (media_id is None or j.mediaFileId == media_id)
    ]


def test_a_completed_transcription_queues_exactly_one_insights_job(fake):
    media = fake.add_media()
    _completed_transcription(fake, media)
    _completed_transcription(fake, media)
    jobs = _insight_jobs(fake)
    assert len(jobs) == 1
    assert jobs[0].requestedById is None and jobs[0].priority == 80
    assert jobs[0].status == "QUEUED"


def _insights_job(fake, media, requested_by=None, attempts=1):
    row = Row(id=f"job_{media.id}", mediaFileId=media.id, jobType="TRANSCRIPT_INSIGHTS",
              status="PROCESSING", attempts=attempts, maxAttempts=3, requestedById=requested_by,
              error=None)
    fake.mediaprocessingjob.rows.append(row)
    return Row(**{**row.__dict__, "mediaFile": media})


def test_an_automatic_job_does_not_replace_an_edited_insight(fake, provider):
    from app.services import media_queue

    media = fake.add_media(transcriptText=ENGLISH, transcriptStatus="COMPLETED")
    provider.replies = [summary_reply("en", quotes=[])]
    asyncio.run(ti.generate(media, user_id=None))
    fake.transcriptinsight.rows[0].editedAt = datetime.now(UTC)
    job = _insights_job(fake, media)
    asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    assert len(fake.transcriptinsight.rows) == 1
    assert len(provider.calls) == 1


def test_consent_withdrawn_after_enqueue_sends_nothing_and_fails_with_the_insights_sentence(
    fake, provider
):
    from app.services import media_queue

    media = fake.add_media(transcriptText=ENGLISH, transcriptStatus="COMPLETED")
    job = _insights_job(fake, media, requested_by="usr_owner")
    fake.consent = SendVerdict(SendDecision.REFUSED, workshop_id="dw_1", refusal=REFUSAL)
    asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    stored = fake.mediaprocessingjob.get(job.id)
    assert stored.status == "FAILED" and stored.error == REFUSAL
    assert "cannot be summarised there" in stored.error
    assert provider.calls == [] and fake.spent == []
    assert fake.consent_sends[-1] is dictation_consent.INSIGHTS
    assert fake.mediafile.get(media.id).transcriptText == ENGLISH
    assert fake.mediafile.get(media.id).transcriptStatus == "COMPLETED"


def test_a_requested_run_spends_the_requesters_allowance_once(fake, provider):
    from app.services import media_queue

    media = fake.add_media(transcriptText=ENGLISH, transcriptStatus="COMPLETED")
    provider.replies = [summary_reply("en", quotes=[])]
    job = _insights_job(fake, media, requested_by="usr_owner")
    asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    assert fake.spent == [("usr_owner", "TRANSCRIPT_INSIGHTS")]


OWNER = SimpleNamespace(id="usr_owner", role="DESIGNER")
OTHER = SimpleNamespace(id="usr_other", role="DESIGNER")
VOLUNTEER = SimpleNamespace(id="usr_volunteer", role="CROWDSOURCE_VOLUNTEER")


def _client(user) -> TestClient:
    from app.api.routes import media as media_routes, transcript_insights as routes
    from app.core.deps import get_current_user

    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.include_router(media_routes.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def _ready(fake, provider, text=ENGLISH, language="en", **columns):
    media = fake.add_media(transcriptText=text, transcriptStatus="COMPLETED", **columns)
    provider.replies = [summary_reply(language, quotes=[])]
    asyncio.run(ti.generate(media, user_id=None))
    return media


def test_with_the_flag_off_all_four_routes_are_404(fake, monkeypatch):
    monkeypatch.setattr(ti, "enabled", lambda: False)
    media = fake.add_media(transcriptText=ENGLISH)
    client = _client(OWNER)
    responses = [
        client.get(f"/api/media/{media.id}/insights"),
        client.get(f"/api/media/insights?ids={media.id}"),
        client.patch(f"/api/media/{media.id}/insights", json={"version": 1, "summaryLines": ["x"]}),
        client.post(f"/api/media/{media.id}/insights/regenerate", json={}),
    ]
    assert [r.status_code for r in responses] == [404] * 4
    assert all(r.json() == {"detail": "Not found"} for r in responses)


def test_a_non_uploader_non_admin_gets_403_on_patch_and_regenerate(fake, provider):
    media = _ready(fake, provider)
    client = _client(OTHER)
    assert client.patch(
        f"/api/media/{media.id}/insights", json={"version": 1, "summaryLines": ["x"]}
    ).status_code == 403
    assert client.post(f"/api/media/{media.id}/insights/regenerate", json={}).status_code == 403


def test_a_workshop_holder_is_refused_by_the_transcripts_own_rule(fake, provider, monkeypatch):
    from fastapi import HTTPException

    from app.services import design_workshop_posts

    async def refuse(_media, _user, **_k):
        raise HTTPException(status_code=403, detail="Inspectors read this and do not rewrite it.")

    monkeypatch.setattr(design_workshop_posts, "refuse_a_holders_media_write", refuse)
    media = _ready(fake, provider)
    client = _client(OWNER)
    assert client.patch(
        f"/api/media/{media.id}/insights", json={"version": 1, "summaryLines": ["x"]}
    ).status_code == 403
    assert client.post(f"/api/media/{media.id}/insights/regenerate", json={}).status_code == 403


def test_patch_stamps_the_server_and_refuses_a_client_stamp(fake, provider):
    media = _ready(fake, provider)
    client = _client(OWNER)
    before = datetime.now(UTC)
    response = client.patch(f"/api/media/{media.id}/insights", json={
        "version": 1, "summaryLines": ["One.", "", "Two."],
        "quotes": [{"original": "The mud is soaked overnight.", "english": "", "speaker": None}],
    })
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["insight"]["summaryLines"] == ["One.", "Two."]
    assert body["insight"]["edited"]["at"]
    row = fake.transcriptinsight.rows[0]
    assert row.editedById == "usr_owner" and row.editedAt >= before
    assert row.generated["summaryLines"][0] == "Dabu printing is done in the village."
    refused = client.patch(
        f"/api/media/{media.id}/insights",
        json={"version": 1, "summaryLines": ["x"], "editedAt": "2026-01-01T00:00:00Z"},
    )
    assert refused.status_code == 422


def test_a_stale_version_is_a_409_version_conflict(fake, provider):
    media = _ready(fake, provider)
    response = _client(OWNER).patch(
        f"/api/media/{media.id}/insights", json={"version": 7, "summaryLines": ["x"]}
    )
    assert response.status_code == 409
    assert response.json() == {
        "detail": "This summary changed since you opened it.", "code": "VERSION_CONFLICT"
    }


def test_regenerating_an_edited_insight_needs_discard_edits(fake, provider):
    media = _ready(fake, provider)
    fake.transcriptinsight.rows[0].editedAt = datetime.now(UTC)
    client = _client(OWNER)
    refused = client.post(
        f"/api/media/{media.id}/insights/regenerate", json={"discardEdits": False}
    )
    assert refused.status_code == 409
    assert refused.json() == {
        "detail": "Regenerating replaces your edits.", "code": "EDITS_WOULD_BE_REPLACED"
    }
    accepted = client.post(
        f"/api/media/{media.id}/insights/regenerate", json={"discardEdits": True}
    )
    assert accepted.status_code == 202 and accepted.json()["state"] == "QUEUED"
    jobs = _insight_jobs(fake)
    assert len(jobs) == 1 and jobs[0].requestedById == "usr_owner"
    again = client.post(f"/api/media/{media.id}/insights/regenerate", json={"discardEdits": True})
    assert again.status_code == 202
    assert len(_insight_jobs(fake)) == 1
    assert fake.spent == []


def test_regenerate_without_consent_is_409_with_the_gate_sentence(fake, provider):
    media = _ready(fake, provider)
    fake.consent = SendVerdict(SendDecision.REFUSED, workshop_id="dw_1", refusal=REFUSAL)
    response = _client(OWNER).post(f"/api/media/{media.id}/insights/regenerate", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == REFUSAL
    assert not _insight_jobs(fake)


def test_a_viewer_who_cannot_read_the_transcript_gets_404_and_is_left_out_of_the_batch(
    fake, provider
):
    theirs = _ready(fake, provider, uploadedById="usr_owner")
    mine = _ready(fake, provider, uploadedById="usr_volunteer")
    fake.scope = ({"usr_volunteer"}, frozenset())
    client = _client(VOLUNTEER)
    assert client.get(f"/api/media/{theirs.id}/insights").status_code == 404
    assert client.get(f"/api/media/{mine.id}/insights").status_code == 200
    batch = client.get(f"/api/media/insights?ids={theirs.id},{mine.id}").json()
    assert list(batch["items"]) == [mine.id]
    assert client.post(
        f"/api/media/{theirs.id}/insights/regenerate", json={}
    ).status_code == 404


def test_editing_the_transcript_requeues_an_unedited_insight_and_only_marks_an_edited_one_stale(
    fake, provider, monkeypatch
):
    from app.api.routes import media as media_routes

    async def _public(row, _viewer=None, **_kwargs):
        return {"id": row.id}

    monkeypatch.setattr(media_routes, "db", fake)
    monkeypatch.setattr(media_routes, "_public", _public)

    async def require_record(_delegate, record_id):
        return fake.mediafile.get(record_id)

    monkeypatch.setattr(media_routes, "require_record", require_record)
    media = _ready(fake, provider)
    asyncio.run(
        media_routes.set_media_transcript(media.id, SimpleNamespace(text="New words."), OWNER)
    )
    assert len(_insight_jobs(fake, media.id)) == 1

    other = _ready(fake, provider)
    fake.transcriptinsight.rows[-1].editedAt = datetime.now(UTC)
    asyncio.run(
        media_routes.set_media_transcript(other.id, SimpleNamespace(text="Changed."), OWNER)
    )
    assert not _insight_jobs(fake, other.id)
    assert _client(OWNER).get(f"/api/media/{other.id}/insights").json()["stale"] is True


def _automatic_job(fake, media, status="QUEUED"):
    row = Row(id=f"auto_{media.id}", mediaFileId=media.id, jobType="TRANSCRIPT_INSIGHTS",
              status=status, attempts=0, maxAttempts=3, requestedById=None, error=None,
              createdAt=datetime.now(UTC))
    fake.mediaprocessingjob.rows.append(row)
    return row


def test_claiming_an_automatic_job_still_checks_consent_and_the_allowance(fake, provider):
    media = _ready(fake, provider)
    fake.transcriptinsight.rows[0].editedAt = datetime.now(UTC)
    auto = _automatic_job(fake, media)
    client = _client(OWNER)
    fake.cap.limit, fake.cap.used = 1, 1
    spent = client.post(f"/api/media/{media.id}/insights/regenerate", json={"discardEdits": True})
    assert spent.status_code == 429 and auto.requestedById is None
    fake.cap.limit = None
    fake.consent = SendVerdict(SendDecision.REFUSED, workshop_id="dw_1", refusal=REFUSAL)
    refused = client.post(f"/api/media/{media.id}/insights/regenerate", json={"discardEdits": True})
    assert refused.status_code == 409 and auto.requestedById is None


@pytest.mark.parametrize(
    ("fault", "sentence"),
    [
        ("the service did not accept the key", ti.KEY_REFUSED),
        ("the service turned the request down", ti.REQUEST_REFUSED),
        ("the file was too large for the service", ti.REQUEST_REFUSED),
    ],
)
def test_a_refused_key_or_request_spends_once_and_closes_the_job(fake, provider, fault, sentence):
    from app.services import media_queue

    provider.fail_on = {1: fault}
    media = fake.add_media(transcriptText=ENGLISH, transcriptStatus="COMPLETED")
    job = _insights_job(fake, media, requested_by="usr_owner")
    asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    stored = fake.mediaprocessingjob.get(job.id)
    assert stored.status == "FAILED" and stored.error == sentence
    assert fake.spent == [("usr_owner", "TRANSCRIPT_INSIGHTS")]
    assert len(provider.calls) == 1


@pytest.mark.parametrize("fault", ["the service was busy", "the service had a problem",
                                   "the service could not be reached"])
def test_a_retried_failure_spends_nothing(fake, provider, fault):
    from app.services import media_queue

    provider.fail_on = {1: fault}
    media = fake.add_media(transcriptText=ENGLISH, transcriptStatus="COMPLETED")
    job = _insights_job(fake, media, requested_by="usr_owner")
    with pytest.raises(RuntimeError):
        asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    assert fake.spent == []
