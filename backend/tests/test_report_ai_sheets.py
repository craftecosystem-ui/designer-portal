from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.services import app_settings, transcript_insights, transcript_portal
from app.services.datareport.contract import ReportContext, ReportOptions
from app.services.datareport.sheets import ai_quotes

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class Links:
    def download(self, media_id: str) -> str:
        return f"/d/{media_id}"

    def open_media(self, media_id: str) -> str:
        return f"/m/{media_id}"

    def open_record(self, kind: str, record_id: str) -> str:
        return f"/r/{kind}/{record_id}"

    def play_from(self, media_id: str, start_ms: int) -> str:
        return f"/m/{media_id}?t={start_ms}"

    def transcript_file(self, media_id: str, fmt: str) -> str:
        return f"/t/{media_id}.{fmt}"

    def section(self, interview_id: str, section_code: str) -> str:
        return f"/s/{interview_id}/{section_code}"

    def data_folder(self, path: str) -> str:
        return f"/f/{path}"

    async def bundle(self, label: str, media_ids: list[str]) -> str:
        return "/b/1"


class Cache:
    def __init__(self) -> None:
        self.store: dict[str, Any] = {}
        self.builds = 0

    async def __call__(self, key: str, factory: Any) -> Any:
        if key not in self.store:
            self.builds += 1
            self.store[key] = await factory()
        return self.store[key]


def make_ctx(records: dict[str, Any], **options: Any) -> ReportContext:
    material = {"records": records, "sheets": []}
    return ReportContext(
        portal="designer",
        user=SimpleNamespace(id="u1"),
        scope=None,
        path="/",
        folder_name="Repository",
        material=material,
        options=ReportOptions(**options),
        links=Links(),
        t=lambda key, default: default,
        data_version="7:42",
        generated_at="2026-11-05T00:00:00Z",
        cache=Cache(),
    )


async def test_missing_quotes_queue_only_with_the_flag_on_and_consent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queued: list[str] = []
    fake_db = SimpleNamespace(mediafile=SimpleNamespace(find_unique=None))

    async def find_unique(where: dict[str, Any]) -> Any:
        return SimpleNamespace(id=where["id"])

    fake_db.mediafile.find_unique = find_unique

    async def none(ids: list[str]) -> dict[str, Any]:
        return {}

    async def jobs(ids: list[str]) -> dict[str, Any]:
        return {"m3": SimpleNamespace(status="FAILED")}

    async def may_send(m: Any) -> tuple[bool, str | None]:
        return (m.id != "m2", None if m.id != "m2" else "Refused")

    async def enqueue(mid: str, *, requested_by_id: str | None = None, priority: int = 80) -> Any:
        queued.append(mid)
        return SimpleNamespace(id="job")

    monkeypatch.setattr("app.core.db.db", fake_db)
    monkeypatch.setattr(transcript_insights, "current_insights", none)
    monkeypatch.setattr(transcript_insights, "latest_jobs", jobs)
    monkeypatch.setattr(transcript_insights, "enqueue", enqueue)
    monkeypatch.setattr(transcript_portal, "may_send", may_send)
    ctx = make_ctx({})

    monkeypatch.setattr(transcript_insights, "enabled", lambda: False)
    assert await ai_quotes._queue_missing(ctx, ["m1", "m2", "m3"]) == 0 and queued == []

    monkeypatch.setattr(transcript_insights, "enabled", lambda: True)
    assert await ai_quotes._queue_missing(ctx, ["m1", "m2", "m3"]) == 1
    assert queued == ["m1"]


async def test_a_report_queues_no_quotes_while_transcribe_only(monkeypatch: pytest.MonkeyPatch) -> None:
    queued: list[str] = []

    async def enqueue(mid: str, *, requested_by_id: str | None = None, priority: int = 80) -> Any:
        queued.append(mid)
        return SimpleNamespace(id="job")

    async def off() -> bool:
        return False

    monkeypatch.setattr(transcript_insights, "enabled", lambda: True)
    monkeypatch.setattr(transcript_insights, "enqueue", enqueue)
    monkeypatch.setattr(app_settings, "load_translation_on", off)
    assert await ai_quotes._queue_missing(make_ctx({}), ["m1", "m2"]) == 0
    assert queued == [], "a download never spends Gemini money while transcribe only"
