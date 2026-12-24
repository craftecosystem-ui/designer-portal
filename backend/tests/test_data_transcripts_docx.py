from __future__ import annotations

import asyncio
import io
import zipfile
from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree

import pytest

from app.api.routes import data_explorer
from app.services import transcript_export, transcript_pipeline
from app.transcription.transcript import render

USER = SimpleNamespace(id="u1", role="MASTER_ADMIN", canDownloadDataset=True)


def _doc(title: str, words: str) -> render.RenderDoc:
    return render.RenderDoc(
        title=title,
        languages=["Hindi"],
        duration_ms=4000,
        speaker_count=1,
        turns=[render.RenderTurn("t1", "Asha", 0, 4000, words, "Indigo & clay", "COMPLETED")],
    )


def _setup(monkeypatch: pytest.MonkeyPatch, media: list[str], refused: set[str], withheld: set[str]) -> None:
    async def scope(_user: Any) -> Any:
        return SimpleNamespace(records={}, media={})

    async def folder(_scope: Any, _norm: str) -> Any:
        seen = {mid: {"mediaId": mid} for mid in media}
        return seen, {mid: SimpleNamespace(id=mid) for mid in media}, False

    async def hidden(ids: list[str]) -> set[str]:
        return {i for i in ids if i in withheld}

    async def render_doc(row: Any) -> Any:
        if row.id in refused:
            raise transcript_pipeline.PipelineRefused("NOT_READY", "no transcript")
        return _doc(f"Talk {row.id}", f"नील {row.id}"), {}

    async def crumbs(_norm: str) -> list[dict[str, str]]:
        return [{"name": "Repository", "path": ""}, {"name": "Kamla", "path": "by-workshop/w"}]

    browser = SimpleNamespace(_norm=lambda p: p.strip("/"), _resolve_crumbs=crumbs)
    monkeypatch.setattr(data_explorer, "_browser", lambda: browser)
    monkeypatch.setattr(data_explorer, "download_scope", scope)
    monkeypatch.setattr(data_explorer, "_folder_transcripts", folder)
    monkeypatch.setattr(transcript_export, "withheld_ids", hidden)
    monkeypatch.setattr(transcript_pipeline, "render_doc", render_doc)


def _export(**kwargs: Any) -> Any:
    return asyncio.run(
        data_explorer.transcript_export_docx(
            **{"path": "by-workshop/w", "format": "docx", "track": "both", "current_user": USER, **kwargs}
        )
    )


def test_one_docx_holds_every_readable_transcript_in_order(monkeypatch):
    _setup(monkeypatch, ["m1", "m2", "m3", "m4"], refused={"m2"}, withheld={"m4"})
    answer = _export()
    assert answer.status_code == 200
    assert answer.body[:2] == b"PK"
    assert "Transcripts" in answer.headers["content-disposition"]
    assert answer.headers["content-disposition"].count(".docx") >= 1
    with zipfile.ZipFile(io.BytesIO(answer.body)) as archive:
        assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= set(archive.namelist())
        xml = archive.read("word/document.xml").decode("utf-8")
    ElementTree.fromstring(xml)
    assert xml.index("Talk m1") < xml.index("Talk m3")
    assert "Talk m2" not in xml and "Talk m4" not in xml
    assert xml.count('w:type="page"') == 1
    assert "Indigo &amp; clay" in xml and xml.count("<w:sectPr") == 1
