import os
import uuid

import pytest

from app.core.db import db
from app.core.security import create_access_token, hash_password

_URL = os.environ.get("DATABASE_URL", "")
_LOCAL = any(host in _URL for host in ("localhost", "127.0.0.1"))

pytestmark = [
    pytest.mark.skipif(
        not _LOCAL,
        reason="needs a LOCAL database; refuses to run against a remote DATABASE_URL",
    ),
    pytest.mark.anyio,
]

PANEL_FILTERS = ["QUEUED", "PROCESSING", "COMPLETED", "FAILED", "CANCELLED"]


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def env():
    from fastapi.testclient import TestClient

    from app.main import app

    stamp = uuid.uuid4().hex[:8]
    await db.connect()
    try:
        designer = await db.user.create(data={
            "email": f"jobs-designer-{stamp}@example.org", "name": "Jobs Designer",
            "role": "DESIGNER", "passwordHash": hash_password("unused"),
        })
        admin = await db.user.create(data={
            "email": f"jobs-admin-{stamp}@example.org", "name": "Jobs Admin",
            "role": "ADMIN", "passwordHash": hash_password("unused"),
        })
        stranger = await db.user.create(data={
            "email": f"jobs-stranger-{stamp}@example.org", "name": "Jobs Stranger",
            "role": "DESIGNER", "passwordHash": hash_password("unused"),
        })
        media = await db.mediafile.create(data={
            "originalFilename": f"queue-{stamp}.m4a",
            "mediaType": "AUDIO",
            "mimeType": "audio/mp4",
            "sizeBytes": 4096,
            "bucket": "test-bucket",
            "objectKey": f"media/{designer.id}/{stamp}-queue.m4a",
            "uploadedById": designer.id,
        })
        own: dict[str, str] = {}
        for job_status in PANEL_FILTERS:
            job = await db.mediaprocessingjob.create(data={
                "jobType": "TRANSCRIPTION",
                "status": job_status,
                "mediaFileId": media.id,
                "requestedById": designer.id,
                "error": f"provider said no ({job_status})" if job_status == "FAILED" else None,
            })
            own[job_status] = job.id
        foreign = await db.mediaprocessingjob.create(data={
            "jobType": "MEASUREMENT",
            "status": "FAILED",
            "mediaFileId": media.id,
            "requestedById": stranger.id,
        })
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        yield {
            "client": client,
            "designer": create_access_token(subject=designer.id),
            "admin": create_access_token(subject=admin.id),
            "own": own,
            "foreign": foreign.id,
        }


class _As:
    def __init__(self, client, token: str) -> None:
        self._client = client
        self._headers = {"Authorization": f"Bearer {token}"}

    def get(self, url: str):
        return self._client.get(url, headers=self._headers)


@pytest.fixture
def client(env):
    return _As(env["client"], env["designer"])


@pytest.fixture
def admin_client(env):
    return _As(env["client"], env["admin"])


def test_the_filter_narrows_within_the_caller_scope_and_never_widens_it(client, admin_client, env):
    mine = client.get("/api/media/jobs?statusFilter=FAILED&pageSize=100")
    assert mine.status_code == 200, mine.text
    ids = {item["id"] for item in mine.json()["items"]}
    assert env["own"]["FAILED"] in ids
    assert env["foreign"] not in ids

    theirs = admin_client.get("/api/media/jobs?statusFilter=FAILED&pageSize=100")
    assert theirs.status_code == 200, theirs.text
    assert env["foreign"] in {item["id"] for item in theirs.json()["items"]}
