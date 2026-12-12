import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from app.services import media_queue


class _QueueDelegate:
    def __init__(self, jobs: list[Any]) -> None:
        self._jobs = jobs
        self.updates: list[dict[str, Any]] = []

    async def find_many(self, **_kwargs: Any) -> list[Any]:
        return list(self._jobs)

    async def find_unique(self, **kwargs: Any) -> Any:
        wanted = (kwargs.get("where") or {}).get("id")
        return next((job for job in self._jobs if job.id == wanted), None)

    async def update(self, **kwargs: Any) -> Any:
        self.updates.append(kwargs)
        return None


class _MediaDelegate:
    def __init__(self) -> None:
        self.update_many_calls: list[dict[str, Any]] = []

    async def update_many(self, **kwargs: Any) -> int:
        self.update_many_calls.append(kwargs)
        return 1


class _DB:
    def __init__(self, jobs: list[Any]) -> None:
        self.mediaprocessingjob = _QueueDelegate(jobs)
        self.mediafile = _MediaDelegate()


def _stale(**overrides: Any) -> SimpleNamespace:
    base = {
        "id": "job-1",
        "jobType": media_queue.TRANSCRIPTION,
        "mediaFileId": "m-1",
        "attempts": 1,
        "maxAttempts": 3,
        "lockedBy": "queue-service",
        "lockedAt": datetime(2026, 9, 3, tzinfo=UTC),
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _recover(monkeypatch, jobs: list[Any]) -> _DB:
    db = _DB(jobs)
    monkeypatch.setattr(media_queue, "db", db)
    asyncio.run(media_queue.recover_stale_processing_jobs())
    return db


def _job_write(db: _DB, index: int = 0) -> dict[str, Any]:
    return db.mediaprocessingjob.updates[index]["data"]


def test_an_exhausted_stale_job_is_finalised_not_requeued(monkeypatch):
    db = _recover(monkeypatch, [_stale(attempts=3, maxAttempts=3)])
    written = _job_write(db)
    assert written["status"] == media_queue.FAILED
    assert written["completedAt"] is not None
    assert written["lockedAt"] is None
    assert written["lockedBy"] is None


def test_burying_a_transcription_job_finalises_its_clip(monkeypatch):
    db = _recover(monkeypatch, [_stale(attempts=3, maxAttempts=3)])
    assert len(db.mediafile.update_many_calls) == 1
    call = db.mediafile.update_many_calls[0]
    assert call["data"]["transcriptStatus"] == media_queue.FAILED
    assert "queue-service" not in call["data"]["transcriptError"], "the worker host is logged, never shown"
    assert "Processing was interrupted" in call["data"]["transcriptError"]


def test_the_clip_write_keeps_the_transcript_preserving_predicate(monkeypatch):
    db = _recover(monkeypatch, [_stale(attempts=3, maxAttempts=3)])
    where = db.mediafile.update_many_calls[0]["where"]
    assert where["id"] == "m-1"
    assert where["OR"] == [{"transcriptText": None}, {"transcriptText": ""}]


def test_a_buried_measurement_job_leaves_the_transcript_columns_alone(monkeypatch):
    db = _recover(monkeypatch, [_stale(jobType=media_queue.MEASUREMENT, attempts=3, maxAttempts=3)])
    assert _job_write(db)["status"] == media_queue.FAILED
    assert db.mediafile.update_many_calls == []


def test_a_clip_write_failure_does_not_abandon_the_rest_of_the_sweep(monkeypatch):
    class _Exploding(_MediaDelegate):
        async def update_many(self, **_kwargs: Any) -> int:
            raise RuntimeError("connection reset")

    jobs = [
        _stale(id="job-1", mediaFileId="m-1", attempts=3, maxAttempts=3),
        _stale(id="job-2", mediaFileId="m-2", attempts=3, maxAttempts=3),
    ]
    db = _DB(jobs)
    db.mediafile = _Exploding()
    monkeypatch.setattr(media_queue, "db", db)
    asyncio.run(media_queue.recover_stale_processing_jobs())
    assert len(db.mediaprocessingjob.updates) == 2
    assert {call["where"]["id"] for call in db.mediaprocessingjob.updates} == {"job-1", "job-2"}
