from __future__ import annotations

import asyncio
import os
import socket
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

import pytest

_DSN = os.environ.get("DATABASE_URL", "")
_PARTS = urlsplit(_DSN) if _DSN else None
_LOCAL = bool(_PARTS and _PARTS.hostname in {"localhost", "127.0.0.1", "::1"})


def _listening() -> bool:
    if not _LOCAL or _PARTS is None:
        return False
    try:
        with socket.create_connection((_PARTS.hostname, _PARTS.port or 5432), timeout=1.0):
            return True
    except OSError:
        return False


pytestmark = pytest.mark.skipif(
    not _listening(),
    reason="needs an exported DATABASE_URL naming a running Postgres on this machine (never backend/.env)",
)


def _run(body: Any) -> Any:
    from app.core.db import db

    async def wrapper() -> Any:
        await db.connect()
        try:
            return await body()
        finally:
            await db.disconnect()

    return asyncio.run(wrapper())


async def _media(owner: Any, tag: str, name: str) -> Any:
    from app.core.db import db

    return await db.mediafile.create(
        data={
            "originalFilename": f"{name}.m4a",
            "mediaType": "AUDIO",
            "mimeType": "audio/mp4",
            "sizeBytes": 1024,
            "bucket": "ci",
            "objectKey": f"media/{owner.id}/{tag}/{name}.m4a",
            "uploadedBy": {"connect": {"id": owner.id}},
        }
    )


def test_rejected_suggestions_and_unreadable_recordings_never_reach_the_matrix_or_the_export(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.db import db
    from app.services import transcript_portal
    from app.services.themes import export, matrix

    async def scenario() -> None:
        tag = uuid4().hex[:10]
        researcher = await db.user.create(
            data={"email": f"th-{tag}@example.org", "name": "Nandini", "role": "RESEARCHER"}
        )
        readable = await _media(researcher, tag, "readable")
        hidden = await _media(researcher, tag, "hidden")

        async def only_readable(rows: list[Any], _viewer: Any) -> set[str]:
            return {str(r.id) for r in rows if r.id == readable.id}

        monkeypatch.setattr(transcript_portal, "readable_ids", only_readable)
        codebook = await db.themecodebook.create(
            data={"title": "Livelihood", "scope": "REPOSITORY", "createdById": researcher.id}
        )
        try:
            kept = await db.theme.create(data={"codebookId": codebook.id, "name": "Income"})
            refused = await db.theme.create(data={"codebookId": codebook.id, "name": "Migration"})
            rows = [
                (kept.id, readable.id, "ACCEPTED", "RESEARCHER", "kept passage"),
                (refused.id, readable.id, "REJECTED", "SUGGESTION", "rejected passage"),
                (kept.id, hidden.id, "ACCEPTED", "RESEARCHER", "hidden passage"),
            ]
            for theme_id, media_id, status, origin, quote in rows:
                await db.themetag.create(
                    data={
                        "themeId": theme_id,
                        "mediaFileId": media_id,
                        "status": status,
                        "origin": origin,
                        "quote": quote,
                        "startMs": 0,
                        "endMs": 1000,
                        "createdById": researcher.id,
                    }
                )

            view = await matrix.matrix(codebook.id, researcher, cursor=None)
            quotes = [q["quote"] for row in view["rows"] for cell in row["cells"].values() for q in cell["quotes"]]
            assert quotes == ["kept passage"]
            assert {t["name"]: t["total"] for t in view["themes"]} == {"Income": 1, "Migration": 0}

            made = await export.export(codebook.id, researcher, fmt="csv")
            body = made.body.decode("utf-8-sig")
            assert "kept passage" in body
            assert "rejected passage" not in body and "hidden passage" not in body
            assert made.filename.startswith("DesignWorkshop_Dataset_") and made.filename.endswith("_Livelihood_Themes.csv")
        finally:
            await db.themecodebook.delete(where={"id": codebook.id})
            await db.mediafile.delete_many(where={"id": {"in": [readable.id, hidden.id]}})
            await db.user.delete(where={"id": researcher.id})

    _run(scenario)
