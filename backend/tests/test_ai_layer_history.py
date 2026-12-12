from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from conftest import needs_db

from app.core.db import db
from app.core.security import create_access_token, hash_password

ROLES = {"designer": "DESIGNER", "admin": "ADMIN", "outsider": "DESIGNER", "uploader": "DESIGNER"}


def _auth(user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=user_id)}"}


@pytest.fixture(scope="module")
def world():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    facts: dict[str, Any] = {"users": {}}

    async def seed() -> None:
        await db.connect()
        try:
            for key, role in ROLES.items():
                email = f"ai-history-{key}-{stamp}@example.org"
                user = await db.user.create(
                    data={
                        "email": email,
                        "name": f"History {key} {stamp}",
                        "role": role,
                        "passwordHash": hash_password("ai-history-test-password"),
                    }
                )
                await db.accessroster.create(
                    data={
                        "email": email,
                        "status": "ACTIVE",
                        "admitRole": role,
                        "joinedAt": datetime.now(UTC),
                        "notes": "Seeded by tests/test_ai_layer_history.py.",
                    }
                )
                await db.designerroster.create(
                    data={"email": email, "isActive": True, "fullName": f"History {key}"}
                )
                facts["users"][key] = user.id
            users = facts["users"]
            workshop = await db.designworkshop.create(
                data={"title": f"AI history {stamp}", "createdById": users["designer"]}
            )
            facts["workshop"] = workshop.id

            async def media(owner: str, name: str, tagged: bool) -> str:
                extra = (
                    {"linkedRecordType": "designWorkshop", "linkedRecordId": workshop.id}
                    if tagged
                    else {}
                )
                row = await db.mediafile.create(
                    data={
                        "originalFilename": name,
                        "mediaType": "AUDIO",
                        "mimeType": "audio/mp4",
                        "sizeBytes": 4096,
                        "bucket": "test-bucket",
                        "objectKey": f"media/{owner}/{stamp}-{name}",
                        "uploadedById": owner,
                        **extra,
                    }
                )
                return row.id

            own = await media(users["designer"], "own.m4a", tagged=True)
            foreign = await media(users["uploader"], "foreign.m4a", tagged=False)

            async def layer(source: str, text: str) -> str:
                row = await db.dwailayer.create(
                    data={
                        "designWorkshopId": workshop.id,
                        "kind": "RAW_TRANSCRIPT",
                        "tier": "TIER_3",
                        "sourceMediaId": source,
                        "provider": "test",
                        "modelId": "test-model",
                        "text": text,
                        "createdById": users["designer"],
                    }
                )
                return row.id

            facts["readable"] = await layer(own, f"The master weaver speaks {stamp}.")
            facts["withheld"] = await layer(foreign, f"Somebody else's recording {stamp}.")
            facts["declined"] = await layer(own, f"A layer somebody said no to {stamp}.")
            at = datetime.now(UTC)
            await db.dwailayerdecision.create(
                data={
                    "layerId": facts["readable"],
                    "decision": "ACCEPTED",
                    "actorId": users["designer"],
                    "createdAt": at - timedelta(minutes=10),
                }
            )
            await db.dwailayerdecision.create(
                data={
                    "layerId": facts["readable"],
                    "decision": "WITHDRAWN",
                    "note": "Speaker labels are wrong",
                    "actorId": users["admin"],
                    "createdAt": at - timedelta(minutes=5),
                }
            )
            await db.dwailayer.update(
                where={"id": facts["declined"]},
                data={"deletedAt": at, "deletedById": users["designer"]},
            )
        finally:
            await db.disconnect()

    asyncio.run(seed())

    answers: dict[str, Any] = {}
    users = facts["users"]
    base = f"/api/design-workshops/{facts['workshop']}/ai-layers"
    with TestClient(app) as client:
        for actor in ("designer", "admin", "outsider"):
            answers[f"history-{actor}"] = client.get(f"{base}/decisions", headers=_auth(users[actor]))
            for key in ("readable", "withheld", "declined"):
                answers[f"{key}-{actor}"] = client.get(
                    f"{base}/{facts[key]}", headers=_auth(users[actor])
                )
        answers["unknown"] = client.get(f"{base}/not-a-layer", headers=_auth(users["designer"]))
    facts["answers"] = answers
    yield facts


@needs_db
def test_a_designer_without_access_to_the_workshop_reads_nothing(world) -> None:
    answers = world["answers"]
    assert answers["history-outsider"].status_code == 404
    for key in ("readable", "withheld", "declined"):
        assert answers[f"{key}-outsider"].status_code == 404, key


@needs_db
def test_one_layers_text_is_withheld_where_the_recording_is_not_the_callers(world) -> None:
    reply = world["answers"]["withheld-designer"]
    assert reply.status_code == 200, reply.text
    layer = reply.json()["layer"]
    assert layer["textWithheld"] is True
    assert not layer.get("text")
    assert not layer.get("preview")
    admin = world["answers"]["withheld-admin"].json()["layer"]
    assert admin["textWithheld"] is False
    assert admin["text"].startswith("Somebody else's recording")


@needs_db
def test_an_id_that_is_not_this_workshops_is_a_404(world) -> None:
    assert world["answers"]["unknown"].status_code == 404
