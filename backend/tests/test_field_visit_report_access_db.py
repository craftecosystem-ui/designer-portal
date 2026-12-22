from __future__ import annotations

import asyncio
import os
import socket
from datetime import UTC, datetime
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

QUOTE = "We dye the cotton with indigo from the village pond."


def test_a_field_visit_report_opens_only_for_people_who_can_read_its_sources() -> None:
    import httpx
    from fastapi import FastAPI

    from app.api.router import api_router
    from app.core import deps
    from app.core.db import db
    from prisma import Json

    async def scenario() -> None:
        tag = uuid4().hex[:10]
        requester = await db.user.create(
            data={"email": f"fvr-{tag}@example.org", "name": "Nandini", "role": "RESEARCHER"}
        )
        stranger = await db.user.create(
            data={"email": f"fvr-x-{tag}@example.org", "name": "Other", "role": "RESEARCHER"}
        )
        workshop = await db.workshop.create(
            data={"title": f"Visit {tag}", "date": datetime.now(UTC), "place": "Bagru", "createdById": requester.id}
        )
        media = await db.mediafile.create(
            data={
                "originalFilename": f"{tag}.m4a",
                "mediaType": "AUDIO",
                "mimeType": "audio/mp4",
                "sizeBytes": 1024,
                "bucket": "ci",
                "objectKey": f"media/{requester.id}/{tag}/interview.m4a",
                "uploadedBy": {"connect": {"id": requester.id}},
            }
        )
        try:
            report = await db.fieldvisitreport.create(
                data={
                    "workshop": {"connect": {"id": workshop.id}},
                    "requestedBy": {"connect": {"id": requester.id}},
                    "status": "DONE",
                    "fileName": "report.pdf",
                    "storageKey": f"reports/workshops/{workshop.id}/{tag}.pdf",
                    "coverage": Json({"sources": [media.id], "photoIds": []}),
                    "sections": Json(
                        [{"sectionId": "s1", "title": "Dyeing", "citations": [{"mediaId": media.id, "quote": QUOTE}]}]
                    ),
                }
            )
            app = FastAPI()
            app.include_router(api_router)
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
                listed = f"/api/workshops/{workshop.id}/field-visit-reports"
                opened = f"/api/field-visit-reports/{report.id}"

                app.dependency_overrides[deps.get_current_user] = lambda: requester
                mine = await client.get(opened)
                assert mine.status_code == 200
                assert [c["quote"] for c in mine.json()["sections"][0]["citations"]] == [QUOTE]
                assert "sources" not in mine.json()["coverage"]
                assert [r["id"] for r in (await client.get(listed)).json()["items"]] == [report.id]

                app.dependency_overrides[deps.get_current_user] = lambda: stranger
                assert (await client.get(listed)).json()["items"] == [], "a report quoting a recording the reader cannot open was listed"
                assert (await client.get(opened)).status_code == 404
                assert (await client.get(f"{opened}/download")).status_code == 404

                await db.workshopassignment.create(
                    data={"workshopId": workshop.id, "userId": requester.id, "assignedById": requester.id}
                )
                assert (await client.get(listed)).status_code == 403, "someone without access to the workshop read its reports"
        finally:
            await db.workshop.delete(where={"id": workshop.id})
            await db.mediafile.delete(where={"id": media.id})
            await db.user.delete_many(where={"id": {"in": [requester.id, stranger.id]}})

    async def wrapper() -> None:
        await db.connect()
        try:
            await scenario()
        finally:
            await db.disconnect()

    asyncio.run(wrapper())
