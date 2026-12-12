import asyncio
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services import dictation_consent
from app.services.dictation_cap import (
    Allowance,
    cap_refusal,
)
from app.services.dictation_consent import (
    ConsentRuleViolation,
    ConsentWritePlan,
    DictationConsent,
    Operation,
    decision_plans,
    gate_refusal,
)

SCHEMA_PRISMA = Path(__file__).resolve().parents[1] / "prisma" / "schema.prisma"
MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "prisma"
    / "migrations"
    / "20260812120000_dw_dictation_consent_and_cap"
    / "migration.sql"
)

AT = datetime(2026, 8, 12, 9, 14, 2, tzinfo=UTC)

_SUMMARY_COLUMNS = (
    "title",
    "templateId",
    "status",
    "workshopCode",
    "workshopKind",
    "scheme",
    "craftName",
    "clusterName",
    "state",
    "district",
    "venue",
    "startDate",
    "endDate",
    "designerName",
    "implementingAgency",
    "sponsor",
    "notes",
    "workshopId",
    "createdById",
    "createdAt",
    "updatedAt",
    "deletedAt",
    "dictationConsentAt",
    "dictationConsentById",
    "reviewNotes",
    "reviewedById",
    "reviewedAt",
    "submissionRound",
)


def _workshop_row(**overrides):
    columns = dict.fromkeys(_SUMMARY_COLUMNS)
    columns["id"] = "wsp_1"
    columns["dictationConsent"] = "NOT_RECORDED"
    columns["submissionRound"] = 0
    columns.update(overrides)
    return SimpleNamespace(**columns)


def assert_sentence(text: str) -> None:
    assert text and text.strip(), "a refusal must say something"
    assert len(text) > 30, f"too terse to be an explanation: {text!r}"
    assert text.rstrip().endswith("."), f"not a sentence: {text!r}"
    assert "code " not in text.lower(), f"names an error code: {text!r}"


def test_only_a_refusal_stops_the_gate():
    assert gate_refusal(DictationConsent.GRANTED) is None
    assert gate_refusal(DictationConsent.NOT_RECORDED) is None
    assert gate_refusal(DictationConsent.REFUSED) is not None


def test_the_workshop_write_touches_only_the_three_consent_columns():
    plans = decision_plans(
        workshop_id="wsp_1", decision=DictationConsent.REFUSED, actor_id="usr_2", at=AT
    )
    assert set(plans.workshop.data) == {
        "dictationConsent",
        "dictationConsentAt",
        "dictationConsentById",
    }


def test_not_recorded_cannot_be_recorded_as_a_decision():
    with pytest.raises(ConsentRuleViolation) as exc:
        decision_plans(
            workshop_id="wsp_1",
            decision=DictationConsent.NOT_RECORDED,
            actor_id="usr_2",
            at=AT,
        )
    assert_sentence(str(exc.value))
    assert "REFUSED" in str(exc.value)


def test_an_unsigned_consent_is_refused():
    with pytest.raises(ConsentRuleViolation) as exc:
        decision_plans(
            workshop_id="wsp_1", decision=DictationConsent.GRANTED, actor_id="  ", at=AT
        )
    assert_sentence(str(exc.value))


def test_a_consent_that_names_no_workshop_is_refused():
    with pytest.raises(ConsentRuleViolation) as exc:
        decision_plans(
            workshop_id="", decision=DictationConsent.GRANTED, actor_id="usr_2", at=AT
        )
    assert_sentence(str(exc.value))


def test_a_device_clock_in_the_future_is_refused_and_never_corrected():
    with pytest.raises(ConsentRuleViolation) as exc:
        decision_plans(
            workshop_id="wsp_1",
            decision=DictationConsent.GRANTED,
            actor_id="usr_2",
            at=AT,
            recorded_at=AT + timedelta(days=200),
        )
    assert_sentence(str(exc.value))
    assert "future" in str(exc.value)


def test_a_consent_can_never_be_written_into_a_stage_entry():
    from app.services import dictation_consent as module

    with pytest.raises(ConsentRuleViolation) as exc:
        ConsentWritePlan(
            table=module.STAGE_TABLE,
            operation=Operation.UPDATE,
            where={"id": "ent_1"},
            data={"data": {"dictationConsent": "GRANTED"}},
        )
    assert module.STAGE_TABLE in str(exc.value)
    assert_sentence(str(exc.value))


def test_the_python_vocabulary_and_the_postgres_enum_agree():
    schema = SCHEMA_PRISMA.read_text(encoding="utf-8")
    match = re.search(
        r"^enum DwDictationConsent \{(.*?)^\}", schema, re.DOTALL | re.MULTILINE
    )
    assert match, "enum DwDictationConsent is not in schema.prisma"
    declared = {
        line.strip()
        for line in match.group(1).splitlines()
        if line.strip() and not line.strip().startswith("//")
    }
    assert declared == {c.value for c in DictationConsent}


def test_the_decision_log_actor_outlives_the_account():
    schema = SCHEMA_PRISMA.read_text(encoding="utf-8")
    assert (
        'actor User @relation("DwWorkshopConsentDecisionActor", fields: [actorId], '
        "references: [id], onDelete: Restrict)" in schema
    )
    assert 'fields: [dictationConsentById], references: [id], onDelete: SetNull' in schema

    sql = MIGRATION.read_text(encoding="utf-8")
    assert (
        'ALTER TABLE "DwWorkshopConsentDecision" ADD CONSTRAINT '
        '"DwWorkshopConsentDecision_actorId_fkey" FOREIGN KEY ("actorId") REFERENCES "User"("id") '
        "ON DELETE RESTRICT" in sql
    )


def test_the_migration_is_additive_and_says_how_to_roll_back():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "DROP TABLE \"DwDictationDailyUsage\";" in sql
    assert "DROP TABLE \"DwWorkshopConsentDecision\";" in sql
    assert 'DROP TYPE "DwDictationConsent";' in sql
    body = sql.split("-- CreateEnum", 1)[1]
    assert "DROP COLUMN" not in body
    assert "DROP TABLE" not in body


def test_a_cap_refuses_only_once_it_is_reached():
    assert cap_refusal(Allowance(day="2026-08-12", limit=40, used=39)) is None
    assert cap_refusal(Allowance(day="2026-08-12", limit=40, used=40)) is not None


class _Clip:
    def __init__(self, size: int = 4096):
        self._bytes = b"\x00" * size
        self.filename = "dictation.webm"
        self.content_type = "audio/webm"
        self.reads = 0
        self._spent = False

    async def read(self, size: int = -1) -> bytes:
        if self._spent:
            return b""
        self._spent = True
        self.reads += 1
        if size is None or size < 0 or size >= len(self._bytes):
            return self._bytes
        return self._bytes


def _plain_request():
    return SimpleNamespace(headers={})


def _person(role: str):
    return SimpleNamespace(id="usr_1", email="x@example.test", name="Test", role=role)


@pytest.fixture
def dictation(monkeypatch):
    from app.api.routes import design_workshops as routes

    async def _unpaused() -> bool:
        return False

    monkeypatch.setattr(routes.app_settings, "load_transcription_paused", _unpaused)

    seen = SimpleNamespace(provider_calls=[], spends=[], allowance=None, transcribed_for=[])

    async def _workshop(workshop_id, user, **kwargs):
        return _workshop_row(id=workshop_id, dictationConsent=state.consent)

    async def _transcribe(content, filename, mime, settings, *, user_id=None, spoken_language=None):
        seen.provider_calls.append((len(content), filename, mime))
        seen.transcribed_for.append(user_id)
        return dict(state.result)

    async def _load_allowance(user_id, *, now=None):
        return state.allowance

    async def _reserve(user_id, day, limit):
        seen.spends.append((user_id, day))
        return state.allowance.used + 1

    async def _refund(user_id, day):
        seen.spends.remove((user_id, day))

    state = SimpleNamespace(
        consent="GRANTED",
        allowance=Allowance(day="2026-08-12", limit=None, used=0),
        result={"status": "COMPLETED", "text": "dabu resist printing", "provider": "deepgram"},
    )

    monkeypatch.setattr(routes, "load_workshop_or_404", _workshop)

    async def _no_ledger_rows(*_a, **_k):
        return {}

    monkeypatch.setattr(routes.dictation_consent.ledger, "current_states", _no_ledger_rows)

    async def _no_linked_artisans(_workshop_ids):
        return []

    monkeypatch.setattr(routes.dictation_consent, "workshop_artisan_ids", _no_linked_artisans)
    monkeypatch.setattr(routes, "transcribe_audio_bytes", _transcribe)
    monkeypatch.setattr(routes, "get_settings", SimpleNamespace)
    monkeypatch.setattr(routes.dictation_cap, "load_allowance", _load_allowance)
    monkeypatch.setattr(routes.dictation_cap, "reserve", _reserve)
    monkeypatch.setattr(routes.dictation_cap, "refund", _refund)

    async def _keep(content, file, result, user, record):
        seen.kept.append((len(content), result.get("status"), getattr(record, "id", None)))
        return "med_1" if result.get("status") == "COMPLETED" else None

    seen.kept = []
    monkeypatch.setattr(routes, "_keep_dictation", _keep)
    return SimpleNamespace(routes=routes, seen=seen, state=state)


@pytest.mark.parametrize("consent", ["NOT_RECORDED", None, "granted"])
def test_a_workshop_with_no_answer_dictates_because_consent_is_assumed_by_default(dictation, consent):
    dictation.state.consent = consent
    payload = asyncio.run(
        dictation.routes.dictate_for_workshop(
            "wsp_1", request=_plain_request(), file=_Clip(), languageHint=None, current_user=_person("DESIGNER")
        )
    )
    assert payload["text"] == "dabu resist printing"
    assert len(dictation.seen.provider_calls) == 1


@pytest.mark.parametrize("consent", ["REFUSED"])
def test_the_workshop_scoped_route_refuses_a_revoked_send_before_touching_a_provider(
    dictation, consent
):
    dictation.state.consent = consent
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            dictation.routes.dictate_for_workshop(
                "wsp_1", request=_plain_request(), file=_Clip(), languageHint=None, current_user=_person("DESIGNER")
            )
        )
    assert exc.value.status_code == 409
    assert_sentence(str(exc.value.detail))
    assert dictation.seen.provider_calls == []
    assert dictation.seen.spends == []


def test_a_consented_workshop_reaches_the_provider_and_gets_its_words_back(dictation):
    payload = asyncio.run(
        dictation.routes.dictate_for_workshop(
            "wsp_1", request=_plain_request(), file=_Clip(), languageHint="or", current_user=_person("DESIGNER")
        )
    )
    assert payload["text"] == "dabu resist printing"
    assert payload["languageHint"] == "or"
    assert len(dictation.seen.provider_calls) == 1
    assert dictation.seen.spends == [("usr_1", "2026-08-12")]
    assert dictation.seen.transcribed_for == ["usr_1"]


def test_a_spent_allowance_refuses_with_a_429_and_uploads_nothing_to_a_provider(dictation):
    dictation.state.allowance = Allowance(day="2026-08-12", limit=40, used=40)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            dictation.routes.dictate_for_workshop(
                "wsp_1", request=_plain_request(), file=_Clip(), languageHint=None, current_user=_person("DESIGNER")
            )
        )
    assert exc.value.status_code == 429
    assert "40" in str(exc.value.detail)
    assert dictation.seen.provider_calls == []
    assert dictation.seen.spends == []


@pytest.mark.parametrize("provider_status", ["COMPLETED", "EMPTY", "FAILED", "RATE_LIMITED"])
def test_every_upload_that_reached_a_provider_is_counted(dictation, provider_status):
    dictation.state.result = {"status": provider_status, "text": "", "provider": "deepgram"}
    asyncio.run(
        dictation.routes.dictate_for_workshop(
            "wsp_1", request=_plain_request(), file=_Clip(), languageHint=None, current_user=_person("DESIGNER")
        )
    )
    assert dictation.seen.spends == [("usr_1", "2026-08-12")]


def test_the_id_less_route_transcribes_nothing_and_charges_nothing(dictation, monkeypatch):
    async def _must_not_load_a_workshop(*args, **kwargs):
        raise AssertionError("the retired route has no workshop to load, and must not grow one")

    async def _must_not_read_an_allowance(*args, **kwargs):
        raise AssertionError("a route that transcribes nothing must not touch a designer's allowance")

    monkeypatch.setattr(dictation.routes, "load_workshop_or_404", _must_not_load_a_workshop)
    monkeypatch.setattr(
        dictation.routes.dictation_cap, "load_allowance", _must_not_read_an_allowance
    )

    clip = _Clip()
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            dictation.routes.dictate(
                file=clip, languageHint=None, current_user=_person("DESIGNER")
            )
        )
    assert exc.value.status_code == 410
    assert dictation.seen.provider_calls == []
    assert dictation.seen.spends == []
    assert clip.reads == 0, "a refusal that reads the upload has spent something to say no"


class _DatabaseTouched(Exception):
    pass


class _Tripwire:
    def __getattr__(self, name: str):
        raise _DatabaseTouched(name)


_CALLER: dict[str, object] = {"user": None}


@pytest.fixture
def api(monkeypatch):
    import sys

    import httpx
    from fastapi import FastAPI

    import app.core.db as core_db
    from app.api.routes import design_workshops as routes
    from app.core import deps

    tripwire = _Tripwire()
    real_db = core_db.db
    monkeypatch.setattr(core_db, "db", tripwire)
    for module in list(sys.modules.values()):
        if (
            getattr(module, "__name__", "").startswith("app.")
            and getattr(module, "db", None) is real_db
        ):
            monkeypatch.setattr(module, "db", tripwire)

    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.dependency_overrides[deps.get_current_user] = lambda: _CALLER["user"]

    def call(role: str, method: str, path: str, body=None, files=None, data=None):
        _CALLER["user"] = _person(role)

        async def run():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://dictation.test"
            ) as c:
                response = await c.request(
                    method,
                    f"/api{path}",
                    json=body if files is None and data is None else None,
                    files=files,
                    data=data,
                )
            payload = response.json() if response.content else {}
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            return SimpleNamespace(
                reached=False, status_code=response.status_code, detail=str(detail)
            )

        try:
            return asyncio.run(run())
        except _DatabaseTouched:
            return SimpleNamespace(reached=True, status_code=None, detail="")

    yield call
    _CALLER["user"] = None


CLIP = {"file": ("dictation.webm", b"\x00" * 32, "audio/webm")}

CONSENT_AND_DICTATION = [
    ("POST", "/design-workshops/wsp_1/dictation-consent", {"decision": "GRANTED"}, None),
    ("POST", "/design-workshops/wsp_1/dictate", None, CLIP),
    ("GET", "/design-workshops/dictation-allowance", None, None),
]


@pytest.mark.parametrize(("method", "path", "body", "files"), CONSENT_AND_DICTATION)
@pytest.mark.parametrize("role", ["RESEARCHER", "PROFESSOR"])
def test_only_the_designer_set_may_record_a_consent_or_spend_a_dictation(
    api, role, method, path, body, files
):
    outcome = api(role, method, path, body, files=files)
    assert outcome.reached is False
    assert outcome.status_code == 403


def test_a_workshop_whose_consent_could_not_be_read_refuses():
    verdict = dictation_consent.verdict_for(None, workshop_id="ws-gone")
    assert verdict.may_send is False
    assert verdict.refusal == dictation_consent.UNREADABLE


def test_the_queue_reads_consent_again_before_it_fetches_a_single_byte():
    import asyncio

    from app.services import media_queue

    fetched: list[str] = []
    finalized: list = []

    def _never(*args, **kwargs):
        fetched.append("object storage was reached for a refused recording")
        raise AssertionError(fetched[-1])

    async def _refuse(media, **kwargs):
        return dictation_consent.SendVerdict(
            dictation_consent.SendDecision.REFUSED,
            workshop_id="ws-7",
            refusal="the artisan withdrew",
        )

    async def _record(job, verdict):
        finalized.append(verdict)

    async def _boom(*args, **kwargs):
        raise AssertionError("a provider was contacted for a recording consent had refused")

    job = SimpleNamespace(
        id="job-1",
        jobType="TRANSCRIPTION",
        mediaFileId="m1",
        mediaFile=SimpleNamespace(
            id="m1",
            objectKey="media/u/1/clip.webm",
            originalFilename="clip.webm",
            mimeType="audio/webm",
            transcriptText=None,
            linkedRecordType="designWorkshop",
            linkedRecordId="ws-7",
        ),
    )

    original = (
        media_queue.dictation_consent.transcription_verdict,
        media_queue._finalize_refused_job,
        media_queue.get_object_bytes,
        media_queue.head_object,
        media_queue.download_to_temp,
        media_queue.transcribe_audio_bytes,
    )
    media_queue.dictation_consent.transcription_verdict = _refuse
    media_queue._finalize_refused_job = _record
    media_queue.get_object_bytes = _never
    media_queue.head_object = _never
    media_queue.download_to_temp = _never
    media_queue.transcribe_audio_bytes = _boom
    try:
        asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    finally:
        (
            media_queue.dictation_consent.transcription_verdict,
            media_queue._finalize_refused_job,
            media_queue.get_object_bytes,
            media_queue.head_object,
            media_queue.download_to_temp,
            media_queue.transcribe_audio_bytes,
        ) = original

    assert fetched == [], fetched
    assert len(finalized) == 1, "the job was neither sent nor closed — it would be retried for ever"
    assert finalized[0].refusal == "the artisan withdrew"


@pytest.fixture
def keeping(monkeypatch):
    from app.api.routes import design_workshops as routes
    from app.services import s3, transcript_insights, transcript_pipeline

    seen = SimpleNamespace(puts=[], created=[], stored=[], queued=[], fail_put=False)

    def _put(key, data, *, mime_type):
        if seen.fail_put:
            raise OSError("bucket unreachable")
        seen.puts.append((key, len(data), mime_type))

    async def _create(*, data, **_kw):
        seen.created.append(data)
        return SimpleNamespace(id="med_9", **{k: v for k, v in data.items() if isinstance(k, str)})

    async def _store(media, result, **_kw):
        seen.stored.append((media.id, result.get("status")))
        return SimpleNamespace(version=1)

    async def _enqueue(media_id):
        seen.queued.append(media_id)

    monkeypatch.setattr(s3, "put_object_bytes", _put)
    monkeypatch.setattr(s3, "public_url_for_key", lambda key: None)
    monkeypatch.setattr(routes, "db", SimpleNamespace(mediafile=SimpleNamespace(create=_create)))
    monkeypatch.setattr(routes, "get_settings", lambda: SimpleNamespace(aws_s3_bucket="ci-bucket"))
    monkeypatch.setattr(transcript_pipeline, "store_transcription", _store)
    monkeypatch.setattr(transcript_insights, "enqueue_after_transcript", _enqueue)
    return SimpleNamespace(routes=routes, seen=seen)


_HEARD = {"status": "COMPLETED", "text": "dabu resist printing", "provider": "elevenlabs", "model": "scribe_v3"}


def test_a_heard_clip_is_stored_named_turned_into_a_transcript_and_queued_for_english(keeping):
    record = SimpleNamespace(id="wsp_1", workshopCode="DW-RJ-0012")
    media_id = asyncio.run(keeping.routes._keep_dictation(b"\x00" * 512, _Clip(), dict(_HEARD), _person("DESIGNER"), record))
    assert media_id == "med_9"
    (key, size, mime), = keeping.seen.puts
    assert key.startswith("media/usr_1/") and size == 512 and mime == "audio/webm"
    leaf = key.rsplit("/", 1)[-1]
    assert re.fullmatch(r"DesignWorkshop_Workshop_\d{4}-\d{2}-\d{2}_\d{4}_DW-RJ-0012_Dictation\.webm", leaf), leaf
    (row,) = keeping.seen.created
    assert row["designWorkshop"] == {"connect": {"id": "wsp_1"}}
    assert row["uploadedBy"] == {"connect": {"id": "usr_1"}}
    assert row["linkedRecordType"] == keeping.routes.DICTATION_LINK_TYPE and row["linkedRecordId"] == "wsp_1"
    assert row["mediaType"] == "AUDIO" and row["objectKey"] == key and row["bucket"] == "ci-bucket"
    assert keeping.seen.stored == [("med_9", "COMPLETED")], "the provider's own answer, no second Scribe call"
    assert keeping.seen.queued == ["med_9"]


def test_a_clip_that_cannot_be_stored_still_leaves_the_words(keeping, caplog):
    keeping.seen.fail_put = True
    record = SimpleNamespace(id="wsp_1", workshopCode=None)
    with caplog.at_level("WARNING"):
        media_id = asyncio.run(keeping.routes._keep_dictation(b"\x00" * 64, _Clip(), dict(_HEARD), _person("DESIGNER"), record))
    assert media_id is None
    assert keeping.seen.created == [] and keeping.seen.stored == []
    assert "dabu" not in caplog.text, "a log line never carries the words"
