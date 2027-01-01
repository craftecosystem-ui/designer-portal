import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from transcribe_recordings_fakes import NO_RECORDINGS

from app.services import media_queue, transcribe_recordings


class _JobDelegate:
    def __init__(self, job: Any) -> None:
        self._job = job
        self.updates: list[dict[str, Any]] = []

    async def find_unique(self, **_kwargs: Any) -> Any:
        return self._job

    async def update(self, **kwargs: Any) -> Any:
        self.updates.append(kwargs.get("data") or {})
        return self._job


class _MediaDelegate:
    def __init__(self) -> None:
        self.update_many_calls: list[dict[str, Any]] = []

    async def update_many(self, **kwargs: Any) -> int:
        self.update_many_calls.append(kwargs)
        return 1

    async def update(self, **kwargs: Any) -> Any:
        self.update_many_calls.append(kwargs)
        return None


class _DB:
    def __init__(self, job: Any) -> None:
        self.mediaprocessingjob = _JobDelegate(job)
        self.mediafile = _MediaDelegate()


def _job(**overrides: Any) -> SimpleNamespace:
    base = {
        "id": "job-1",
        "jobType": media_queue.TRANSCRIPTION,
        "mediaFileId": "m-1",
        "attempts": 3,
        "maxAttempts": 3,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _fail(monkeypatch, job: Any, exc: Exception = RuntimeError("S3 unreachable")) -> _DB:
    db = _DB(job)
    monkeypatch.setattr(media_queue, "db", db)
    asyncio.run(media_queue._handle_job_failure(job.id, exc))
    return db


def test_an_exhausted_transcription_marks_the_clip_failed(monkeypatch):
    db = _fail(monkeypatch, _job())
    assert db.mediaprocessingjob.updates[0]["status"] == media_queue.FAILED
    assert len(db.mediafile.update_many_calls) == 1
    written = db.mediafile.update_many_calls[0]["data"]
    assert written["transcriptStatus"] == media_queue.FAILED
    assert "S3 unreachable" in written["transcriptError"]


def test_an_existing_transcript_is_never_relabelled(monkeypatch):
    db = _fail(monkeypatch, _job())
    where = db.mediafile.update_many_calls[0]["where"]
    assert where["id"] == "m-1"
    assert where["OR"] == [{"transcriptText": None}, {"transcriptText": ""}]


def test_a_measurement_job_leaves_the_transcript_columns_alone(monkeypatch):
    db = _fail(monkeypatch, _job(jobType=media_queue.MEASUREMENT))
    assert db.mediafile.update_many_calls == []


RAW = "**Interviewer:** what dye is that?\n**Interviewee:** Indigo.\n"


def _run_transcription(monkeypatch, refine: Any, mode: str = "REFINED_TRANSLATED") -> dict[str, Any]:
    applied: dict[str, Any] = {}

    async def _verdict(*_a: Any, **_k: Any) -> Any:
        return SimpleNamespace(may_send=True, refusal=None)

    async def _transcribe(*_a: Any, **_k: Any) -> dict[str, Any]:
        return {"status": "COMPLETED", "text": RAW}

    async def _apply(_job: Any, result: dict[str, Any]) -> None:
        applied.update(result)

    async def _settings(*_a: Any, **_k: Any) -> dict[str, Any]:
        return {}

    monkeypatch.setattr(media_queue.dictation_consent, "transcription_verdict", _verdict)
    monkeypatch.setattr(transcribe_recordings, "db", NO_RECORDINGS)
    monkeypatch.setattr(media_queue, "head_object", lambda _key: None)
    monkeypatch.setattr(media_queue, "download_to_temp", lambda _key, **_kw: "/tmp/fake-audio")
    monkeypatch.setattr(media_queue, "discard_temp", lambda _path: None)
    monkeypatch.setattr(media_queue, "get_object_bytes", lambda _key: b"audio")
    monkeypatch.setattr(media_queue, "transcribe_audio_bytes", _transcribe)
    monkeypatch.setattr(media_queue, "load_app_settings", _settings)
    monkeypatch.setattr(media_queue, "transcription_mode", lambda _s: mode)
    monkeypatch.setattr(media_queue, "refine_transcript_text", refine)
    monkeypatch.setattr(media_queue, "_apply_transcription_result", _apply)

    job = SimpleNamespace(
        id="job-1",
        jobType=media_queue.TRANSCRIPTION,
        mediaFileId="m-1",
        mediaFile=SimpleNamespace(
            objectKey="k", originalFilename="i.m4a", mimeType="audio/mp4", id="m-1"
        ),
    )
    asyncio.run(media_queue._process_job(job, SimpleNamespace()))
    return applied


def test_a_refinement_that_raises_falls_back_to_the_raw_transcript(monkeypatch):
    async def _boom(*_a: Any, **_k: Any) -> dict[str, Any]:
        raise RuntimeError("refiner 500")

    applied = _run_transcription(monkeypatch, _boom)
    assert applied["status"] == "COMPLETED"
    assert applied["text"] == RAW
    assert "formattedTranscript" not in applied


@pytest.mark.parametrize("mode", ["RAW", "REFINED"])
def test_transcribe_only_modes_never_pay_for_a_refinement(monkeypatch, mode):
    calls: list[Any] = []

    async def _refine(*a: Any, **_k: Any) -> dict[str, Any]:
        calls.append(a)
        return {"status": "COMPLETED", "refined": "refined"}

    applied = _run_transcription(monkeypatch, _refine, mode)
    assert calls == []
    assert applied["text"] == RAW
    assert "formattedTranscript" not in applied


class _QueueDelegate:
    def __init__(self, jobs: list[Any]) -> None:
        self._jobs = jobs
        self.updates: list[dict[str, Any]] = []
        self.update_many_calls: list[dict[str, Any]] = []

    async def find_many(self, **_kwargs: Any) -> list[Any]:
        return list(self._jobs)

    async def update(self, **kwargs: Any) -> Any:
        self.updates.append(kwargs)
        return self._jobs[0]

    async def update_many(self, **kwargs: Any) -> int:
        self.update_many_calls.append(kwargs)
        return 1


def _drain_under_rate_limit(
    monkeypatch, *, retry_after: float | None = None, consecutive: int = 0
) -> _QueueDelegate:
    job = SimpleNamespace(
        id="job-1", jobType=media_queue.TRANSCRIPTION, mediaFileId="m-1", attempts=2
    )
    delegate = _QueueDelegate([job])

    async def _settings(*_a: Any, **_k: Any) -> dict[str, Any]:
        return {}

    async def _lock(_job_id: str, _worker_id: str) -> Any:
        return job

    async def _process(_job: Any, _settings_obj: Any) -> None:
        raise media_queue.RateLimited(retry_after)

    monkeypatch.setattr(media_queue, "db", SimpleNamespace(mediaprocessingjob=delegate))
    monkeypatch.setattr(media_queue, "load_app_settings", _settings)
    monkeypatch.setattr(media_queue, "within_processing_window", lambda _s: True)
    monkeypatch.setattr(media_queue, "_lock_job", _lock)
    monkeypatch.setattr(media_queue, "_process_job", _process)
    monkeypatch.setattr(media_queue, "_rate_limit_cooldown_until", None)
    monkeypatch.setattr(media_queue, "_consecutive_rate_limits", consecutive)
    asyncio.run(
        media_queue.process_next_media_jobs(
            limit=1, settings=SimpleNamespace(media_queue_batch_size=1), recover=False
        )
    )
    return delegate


def test_being_throttled_still_costs_the_job_no_attempt(monkeypatch):
    delegate = _drain_under_rate_limit(monkeypatch)
    assert delegate.updates[0]["data"]["attempts"] == 2
    assert "attempts" not in delegate.update_many_calls[0]["data"]
