from __future__ import annotations

from typing import Any

from prisma.errors import UniqueViolationError

from app.services import job_supersede, questionnaire_consent as consent_gate
from app.services.transcription_store import open_key

QUEUED = "QUEUED"
TRANSCRIPTION = "TRANSCRIPTION"
PAUSED_REASON = "Transcription is paused."


def _db(client: Any) -> Any:
    if client is not None:
        return client
    from app.core.db import db

    return db


async def is_paused(client: Any = None) -> bool:
    try:
        rows = await _db(client).query_raw('SELECT "transcriptionPaused" FROM "AppSetting" WHERE "id" = $1', "singleton")
    except Exception:  # noqa: BLE001 - a settings failure must never start a provider call
        return True
    if not rows:
        return True
    return bool(rows[0].get("transcriptionPaused", True))


async def _open_job(media_id: str, client: Any) -> Any:
    return await _db(client).mediaprocessingjob.find_first(
        where={"mediaFileId": media_id, "jobType": TRANSCRIPTION, "status": {"in": ["QUEUED", "PROCESSING"]}}
    )


async def _verified_twin(media: Any, client: Any) -> Any:
    sha = getattr(media, "contentSha256", None)
    if not sha or not getattr(media, "shaVerifiedAt", None):
        return None
    return await _db(client).mediafile.find_first(
        where={
            "contentSha256": sha,
            "shaVerifiedAt": {"not": None},
            "transcriptStatus": "COMPLETED",
            "transcriptEditedById": None,
            "removedAt": None,
            "id": {"not": str(media.id)},
        },
        order={"createdAt": "asc"},
    )


async def enqueue(
    media_id: str, reason: str, *, requested_by_id: str | None = None, client: Any = None
) -> dict[str, Any]:
    db = _db(client)
    paused = await is_paused(db)
    media = await db.mediafile.find_unique(where={"id": media_id})
    if media is None:
        return {"status": "FAILED", "paused": paused, "jobId": None, "reason": "media not found"}
    gate = await consent_gate.verdict(media_id, client=db)
    if gate != consent_gate.ALLOW:
        status = consent_gate.TRANSCRIPT_STATUS_FOR[gate]
        await db.mediafile.update(where={"id": media_id}, data={"transcriptStatus": status})
        return {"status": status, "paused": paused, "jobId": None}
    twin = await _verified_twin(media, db)
    if twin is not None:
        await db.mediafile.update(
            where={"id": media_id},
            data={
                "transcriptStatus": "SKIPPED_DUPLICATE",
                "transcriptText": getattr(twin, "transcriptText", None),
                "transcriptSummary": getattr(twin, "transcriptSummary", None),
            },
        )
        return {"status": "SKIPPED_DUPLICATE", "paused": paused, "jobId": None, "copiedFrom": twin.id}
    job = await _open_job(media_id, db)
    if job is None:
        data: dict[str, Any] = {
            "jobType": TRANSCRIPTION,
            "status": QUEUED,
            "priority": 50,
            "mediaFileId": media_id,
        }
        if requested_by_id:
            data["requestedById"] = requested_by_id
        data["openKey"] = open_key(media_id, TRANSCRIPTION)
        try:
            job = await job_supersede.open_job(data, client=db)
        except UniqueViolationError:
            job = await db.mediaprocessingjob.find_first(where={"openKey": data["openKey"]})
            if job is None:
                raise
    await db.mediafile.update(where={"id": media_id}, data={"transcriptStatus": QUEUED})
    return {"status": QUEUED, "paused": paused, "jobId": job.id}


async def previews(markdown_by_id: dict[str, str | None], *, client: Any = None) -> dict[str, Any]:
    from app.services import transcript_pipeline

    return await transcript_pipeline.previews(markdown_by_id, client=client)
