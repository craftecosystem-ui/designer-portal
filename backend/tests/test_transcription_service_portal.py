from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
import requests

from app.services import app_settings, media_queue, transcription_jobs


def _never(*_a: Any, **_k: Any) -> Any:
    raise AssertionError("a provider was called")


def test_a_missing_settings_row_reads_as_paused_and_a_row_can_unpause() -> None:
    assert app_settings.transcription_paused(None) is True
    assert app_settings.transcription_paused(SimpleNamespace(transcriptionPaused=True)) is True
    assert app_settings.transcription_paused(SimpleNamespace(transcriptionPaused=False)) is False


def test_while_paused_the_drain_never_selects_a_transcription_job(monkeypatch) -> None:
    seen: list[dict[str, Any]] = []

    class _Jobs:
        async def find_many(self, **kwargs: Any) -> list[Any]:
            seen.append(kwargs["where"])
            return []

    async def _row(*_a: Any, **_k: Any) -> Any:
        return SimpleNamespace(transcriptionPaused=True, batchWindowEnabled=False)

    async def _recover() -> int:
        return 0

    monkeypatch.setattr(media_queue, "db", SimpleNamespace(mediaprocessingjob=_Jobs()))
    monkeypatch.setattr(media_queue, "load_app_settings", _row)
    monkeypatch.setattr(media_queue, "recover_stale_processing_jobs", _recover)
    monkeypatch.setattr(requests, "post", _never)
    monkeypatch.setattr(media_queue.transcript_insights, "enabled", lambda: True)
    asyncio.run(
        media_queue.process_next_media_jobs(
            limit=5, settings=SimpleNamespace(media_queue_batch_size=5)
        )
    )
    assert seen and seen[0]["jobType"] == {"not": media_queue.TRANSCRIPTION}


def test_transcribe_now_refuses_while_paused_and_sends_nothing(monkeypatch) -> None:
    async def _row(*_a: Any, **_k: Any) -> Any:
        return None

    async def _verdict(*_a: Any, **_k: Any) -> Any:
        return SimpleNamespace(may_send=True, refusal=None)

    monkeypatch.setattr(media_queue.dictation_consent, "transcription_verdict", _verdict)
    monkeypatch.setattr(media_queue, "load_app_settings", _row)
    monkeypatch.setattr(media_queue, "transcribe_audio_bytes", _never)
    monkeypatch.setattr(requests, "post", _never)
    with pytest.raises(transcription_jobs.TranscriptionPaused) as caught:
        asyncio.run(
            media_queue.transcribe_media_now(
                SimpleNamespace(id="m-1", objectKey="k"), SimpleNamespace()
            )
        )
    assert str(caught.value) == "Transcription is paused."


def test_enqueue_reuses_the_open_job_instead_of_paying_twice(monkeypatch) -> None:
    existing = SimpleNamespace(id="job-open")
    created: list[Any] = []

    class _Jobs:
        async def find_first(self, **_kwargs: Any) -> Any:
            return existing

        async def create(self, **kwargs: Any) -> Any:
            created.append(kwargs)
            return SimpleNamespace(id="job-new")

    class _Media:
        async def update(self, **_kwargs: Any) -> Any:
            return None

    async def _verdict(*_a: Any, **_k: Any) -> Any:
        return SimpleNamespace(may_send=True, refusal=None)

    monkeypatch.setattr(media_queue.dictation_consent, "transcription_verdict", _verdict)
    monkeypatch.setattr(
        media_queue, "db", SimpleNamespace(mediaprocessingjob=_Jobs(), mediafile=_Media())
    )
    jobs = asyncio.run(
        media_queue.enqueue_media_processing_jobs(
            {"id": "m-1", "mediaType": "AUDIO"},
            ["TRANSCRIPTION"],
            "u-1",
            SimpleNamespace(media_queue_job_max_attempts=3),
        )
    )
    assert jobs == [existing]
    assert created == []


def test_a_budget_deferral_requeues_without_spending_an_attempt(monkeypatch) -> None:
    updates: list[dict[str, Any]] = []

    class _Rows:
        async def update(self, **kwargs: Any) -> Any:
            updates.append(kwargs)

    async def _row(*_a: Any, **_k: Any) -> Any:
        return SimpleNamespace(transcriptionPaused=False, batchWindowEnabled=False)

    monkeypatch.setattr(
        media_queue, "db", SimpleNamespace(mediaprocessingjob=_Rows(), mediafile=_Rows())
    )
    monkeypatch.setattr(media_queue, "load_app_settings", _row)
    job = SimpleNamespace(id="job-1", mediaFileId="m-1", attempts=2)
    asyncio.run(
        media_queue._apply_transcription_result(
            job, {"status": "RATE_LIMITED", "reason": "budget", "message": "The budget is used up."}
        )
    )
    job_write = next(u for u in updates if u["where"] == {"id": "job-1"})
    assert job_write["data"]["status"] == media_queue.QUEUED
    assert job_write["data"]["attempts"] == 1
    assert job_write["data"]["runAfter"] > datetime.now(UTC)


def test_a_cache_hit_copies_the_transcript_and_calls_no_provider(monkeypatch, tmp_path) -> None:
    audio = tmp_path / "clip.m4a"
    audio.write_bytes(b"same bytes")
    hit = SimpleNamespace(
        provider="deepgram",
        model="nova-3",
        text="ringal ki tokri",
        segments=[],
        language="multi",
        speakers=1,
    )

    class _Store:
        async def cache_get(self, sha: str, options: str) -> Any:
            return hit

        async def record_usage(self, *_a: Any, **_k: Any) -> None:
            return None

    class _Media:
        async def update(self, **_kwargs: Any) -> Any:
            return None

    monkeypatch.setattr(transcription_jobs, "PrismaTranscriptionStore", _Store)
    monkeypatch.setattr(transcription_jobs, "db", SimpleNamespace(mediafile=_Media()))
    result = asyncio.run(
        transcription_jobs.transcribe_recording(
            SimpleNamespace(
                id="m-1", originalFilename="clip.m4a", mimeType="audio/mp4", checksum=None
            ),
            SimpleNamespace(),
            source_path=str(audio),
            transcribe=_never,
        )
    )
    assert result["status"] == "COMPLETED" and result["cacheHit"] is True
    assert result["text"] == "ringal ki tokri"
    assert transcription_jobs.transcript_extras(result)["transcriptProvider"] == "cache"
