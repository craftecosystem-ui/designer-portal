from collections.abc import Iterator

import httpx
import pytest
from fastapi import FastAPI

from app.core.config import get_settings

_ORIGIN = "http://localhost:3000"


def _build(**env: str) -> Iterator[FastAPI]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("BACKEND_CORS_ORIGINS", _ORIGIN)
        for name, value in env.items():
            patch.setenv(name, value)
        get_settings.cache_clear()
        from app.main import create_app

        yield create_app()
    get_settings.cache_clear()


@pytest.fixture(scope="module")
def limited_app() -> Iterator[FastAPI]:
    yield from _build(
        SCALE_RATE_LIMIT_ENABLED="true",
        SCALE_RATE_LIMIT_REQUESTS="1",
        SCALE_RATE_LIMIT_WINDOW_SECONDS="60",
    )


async def test_a_refused_request_still_carries_the_cors_header(limited_app: FastAPI) -> None:
    transport = httpx.ASGITransport(app=limited_app, client=("203.0.113.55", 40001))
    async with httpx.AsyncClient(transport=transport, base_url="http://api.test") as client:
        headers = {"Origin": _ORIGIN}
        spent = await client.get("/api/no-such-route", headers=headers)
        refused = await client.get("/api/no-such-route", headers=headers)

    assert spent.status_code == 404
    assert refused.status_code == 429
    assert refused.headers["access-control-allow-origin"] == _ORIGIN
    assert refused.headers["content-security-policy"]
    assert refused.headers["x-content-type-options"] == "nosniff"
    assert refused.headers["x-ratelimit-limit"] == "1"
    assert refused.headers["cache-control"] == "no-store"
