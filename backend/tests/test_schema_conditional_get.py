import dataclasses
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.routes import design_workshops as routes
from app.core import deps
from app.services import stage_schema as ss


@pytest.fixture
def client() -> httpx.AsyncClient:
    app = FastAPI()
    app.include_router(routes.router, prefix="/api")
    app.dependency_overrides[deps.get_current_user] = lambda: SimpleNamespace(
        id="user-designer", email="designer@example.test", role="DESIGNER"
    )
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://dw.test")


SCHEMA = "/api/design-workshops/schema"


def _restage(**field_changes: Any) -> tuple[Any, ...]:
    stages = ss.stages()
    stage, entity = stages[0], stages[0].entities[0]
    field = dataclasses.replace(entity.fields[0], **field_changes)
    entity = dataclasses.replace(entity, fields=(field, *entity.fields[1:]))
    return (dataclasses.replace(stage, entities=(entity, *stage.entities[1:])), *stages[1:])


async def _fetch(client: httpx.AsyncClient, **kwargs: Any) -> httpx.Response:
    return await client.get(SCHEMA, **kwargs)


async def test_returning_the_tag_gets_a_304_with_no_body(client: httpx.AsyncClient) -> None:
    first = await _fetch(client)
    second = await _fetch(client, headers={"If-None-Match": first.headers["etag"]})

    assert second.status_code == 304
    assert second.content == b""
    assert second.headers["etag"] == first.headers["etag"]
    assert second.headers["cache-control"] == first.headers["cache-control"]
    assert second.headers["vary"] == "Accept-Encoding"


def _app_without_identity() -> httpx.AsyncClient:
    from app.main import create_app

    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://dw.test"
    )


async def test_the_tag_is_not_a_way_past_the_identity_dependency() -> None:
    async with _app_without_identity() as client:
        refused = await client.get(SCHEMA, headers={"If-None-Match": "*"})

    assert refused.status_code == 401
    assert refused.json() == {"detail": "Sign in to continue."}
    assert "stages" not in refused.text


async def test_a_stale_tag_from_an_older_registry_gets_the_whole_body(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = await _fetch(client)
    stale = first.headers["etag"]

    monkeypatch.setattr(ss, "STAGES", _restage(label="Renamed by the ministry"))

    second = await _fetch(client, headers={"If-None-Match": stale})
    assert second.status_code == 200
    assert second.headers["etag"] != stale


async def test_the_tag_also_moves_for_a_change_the_version_digest_does_cover(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = await _fetch(client)
    version_before = ss.registry_version()

    current = ss.stages()[0].entities[0].fields[0].type
    replacement = ss.FieldType.INT if current is not ss.FieldType.INT else ss.FieldType.TEXT
    monkeypatch.setattr(ss, "STAGES", _restage(type=replacement))

    after = await _fetch(client)
    assert after.headers["etag"] != before.headers["etag"]
    assert ss.registry_version() != version_before


async def test_an_enum_option_relabelled_moves_the_tag(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = await _fetch(client)
    version_before = ss.registry_version()

    name = next(iter(ss.ENUMS))
    key = next(iter(ss.ENUMS[name]))
    monkeypatch.setitem(ss.ENUMS[name], key, ss.ENUMS[name][key] + " (corrected)")

    after = await _fetch(client)
    assert after.headers["etag"] != before.headers["etag"]
    assert ss.registry_version() == version_before
