from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from app.services.data_explorer import counts


class _Media:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows
        self.calls: list[dict[str, Any]] = []

    async def group_by(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append(kwargs)
        return self.rows


def _fake(monkeypatch: pytest.MonkeyPatch, rows: list[dict[str, Any]]) -> _Media:
    media = _Media(rows)
    monkeypatch.setattr(counts, "db", SimpleNamespace(mediafile=media))
    return media


def _folders(*leaves: str, parent: str) -> list[dict[str, Any]]:
    return [{"kind": "folder", "name": leaf, "path": f"{parent}/{leaf}"} for leaf in leaves]


def _row(column: str, key: str, n: int, size: int | None) -> dict[str, Any]:
    return {column: key, "_count": {"_all": n}, "_sum": {"sizeBytes": size}}


def test_type_folders_count_with_one_grouped_query(monkeypatch):
    media = _fake(
        monkeypatch,
        [_row("mediaType", "IMAGE", 3, 300), _row("mediaType", "PDF", 1, 10), _row("mediaType", "DOCUMENT", 2, None)],
    )
    entries = _folders("images", "videos", "audios", "transcripts", "documents", "other", parent="by-type")
    entries.append({"kind": "file", "name": "x"})
    asyncio.run(counts.fill("by-type", entries, SimpleNamespace(media={"uploadedById": "u1"})))
    got = {e["name"]: (e["count"], e["bytes"]) for e in entries if e["kind"] == "folder"}
    assert got == {
        "images": (3, 300),
        "videos": (0, 0),
        "audios": (0, 0),
        "transcripts": (None, None),
        "documents": (3, 10),
        "other": (0, 0),
    }
    assert "count" not in entries[-1]
    (call,) = media.calls
    assert call["by"] == ["mediaType"] and call["count"] is True and call["sum"] == {"sizeBytes": True}
    assert {"removedAt": None, "apart": False} in call["where"]["AND"] and {"uploadedById": "u1"} in call["where"]["AND"]
