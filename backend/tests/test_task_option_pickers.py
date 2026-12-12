import os
import uuid
from datetime import UTC, datetime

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


STAMP = uuid.uuid4().hex[:8]


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="module")
async def env():
    from fastapi.testclient import TestClient

    from app.main import app

    await db.connect()
    try:
        caller = await db.user.create(data={
            "email": f"opt-caller-{STAMP}@example.org",
            "name": f"Caller {STAMP}",
            "role": "ADMIN",
            "passwordHash": hash_password("unused"),
        })
        early = []
        for index in range(6):
            early.append(await db.user.create(data={
                "email": f"opt-early-{index}-{STAMP}@example.org",
                "name": f"Aaa {STAMP} Early {index}",
                "role": "RESEARCHER",
                "passwordHash": hash_password("unused"),
            }))
        late = await db.user.create(data={
            "email": f"opt-late-{STAMP}@example.org",
            "name": f"Zzz {STAMP} Late",
            "role": "RESEARCHER",
            "passwordHash": hash_password("unused"),
        })
        peer = await db.user.create(data={
            "email": f"opt-peer-{STAMP}@example.org",
            "name": f"Aaa {STAMP} Peer",
            "role": "ADMIN",
            "passwordHash": hash_password("unused"),
        })
        twins = []
        for index in range(3):
            twins.append(await db.user.create(data={
                "email": f"opt-twin-{index}-{STAMP}@example.org",
                "name": f"Twin {STAMP}",
                "role": "RESEARCHER",
                "passwordHash": hash_password("unused"),
            }))

        workshops = []
        for index in range(2):
            workshops.append(await db.workshop.create(data={
                "title": f"Workshop {STAMP} {index}",
                "place": f"Place {STAMP}",
                "date": datetime(2026, 3, 1 + index, tzinfo=UTC),
                "createdById": caller.id,
            }))
        artisans = []
        for index in range(3):
            artisans.append(await db.artisan.create(data={
                "name": f"Artisan {STAMP} {index}",
                "place": f"Village {STAMP}",
                "createdById": caller.id,
            }))
    finally:
        await db.disconnect()

    with TestClient(app) as client:
        client.headers.update({"Authorization": f"Bearer {create_access_token(subject=caller.id)}"})
        yield {
            "client": client,
            "caller": caller.id,
            "early": [u.id for u in early],
            "late": late.id,
            "peer": peer.id,
            "twins": sorted(u.id for u in twins),
            "workshops": [w.id for w in workshops],
            "artisans": [a.id for a in artisans],
        }


@pytest.fixture
def client(env):
    return env["client"]


def _options(client, **params):
    response = client.get("/api/tasks/options", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_the_caller_is_never_offered_themselves(client, env):
    payload = _options(client, search=f"Caller {STAMP}")
    assert payload["assignees"] == []
