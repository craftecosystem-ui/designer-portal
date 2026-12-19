import asyncio
import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.routes import data_browser, export


class _Rec:
    def __init__(self, **kw: Any) -> None:
        self.__dict__.update(kw)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)
        return None


class _Rows:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows

    async def find_many(self, where: Any = None, take: int | None = None, **_: Any) -> list[Any]:
        return self.rows[:take] if take else list(self.rows)


def _collect(app: FastAPI, path: str) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://manifest.test") as client:
            return await client.get(path)

    return asyncio.run(run())


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch):
    admin = SimpleNamespace(id="admin", email="admin@example.test", name="Admin", role="ADMIN")

    application = FastAPI()
    application.include_router(export.router, prefix="/api")

    tables: dict[str, _Rows] = {}

    class _Tables:
        def __getattr__(self, name: str) -> Any:
            return tables.setdefault(name, _Rows([]))

    monkeypatch.setattr(export, "db", _Tables())
    monkeypatch.setattr(export, "can_download_dataset", lambda _user: True)

    async def _no_filter(*_args: Any, **_kw: Any) -> dict[str, Any]:
        return {}

    monkeypatch.setattr(export, "owned_or_granted_where", _no_filter)
    application.dependency_overrides[export.get_current_user] = lambda: admin

    class _Stack:
        def table(self, delegate: str, rows: list[Any]) -> None:
            tables[delegate] = _Rows(rows)

        def get(self, path: str) -> httpx.Response:
            return _collect(application, path)

    return _Stack()


def _workshop(**kw: Any) -> _Rec:
    fields: dict[str, Any] = {
        "id": "w1",
        "title": "Bagru Block Printers",
        "crafts": [],
        "artisans": [],
    }
    fields.update(kw)
    return _Rec(**fields)


def _ndjson_app(files: list[dict[str, Any]], truncated: bool = False, skipped: int = 0) -> FastAPI:
    application = FastAPI()

    @application.get("/manifest")
    async def manifest() -> Any:  # pragma: no cover - exercised over HTTP
        return data_browser.manifest_ndjson_response(
            files, 0, truncated, "test.ndjson", skipped_media=skipped
        )

    return application


def test_a_manifest_larger_than_one_chunk_is_whole() -> None:
    files = [{"path": f"f{i}.jpg", "url": f"https://bucket/{i}"} for i in range(503)]

    response = _collect(_ndjson_app(files), "/manifest")

    paths = [json.loads(line)["path"] for line in response.text.splitlines()]
    assert paths == [f"f{i}.jpg" for i in range(503)]


def test_the_dataset_manifest_streams_the_same_entries_the_json_shape_carries(api) -> None:
    api.table("workshop", [_workshop()])

    plain = api.get("/api/export/dataset")
    streamed = api.get("/api/export/dataset?stream=1")

    assert plain.status_code == 200 and streamed.status_code == 200
    assert plain.headers["content-type"].startswith("application/json")
    assert streamed.headers["content-type"].startswith(data_browser.MANIFEST_NDJSON_MEDIA_TYPE)

    expected = plain.json()["files"]
    got = [json.loads(line) for line in streamed.text.splitlines()]
    assert got == expected
    assert got, "the fixture must produce at least one entry or this asserts nothing"
    assert streamed.headers[data_browser.MANIFEST_TOTAL_HEADER] == str(plain.json()["totalFiles"])


def test_an_old_client_that_never_sends_stream_is_answered_exactly_as_before(api) -> None:
    api.table("workshop", [_workshop()])

    silent = api.get("/api/export/dataset")
    explicit = api.get("/api/export/dataset?stream=0")

    assert silent.headers["content-type"].startswith("application/json")
    assert explicit.headers["content-type"].startswith("application/json")
    assert silent.json() == explicit.json()


def test_an_unauthorised_caller_is_refused_before_anything_is_streamed(api, monkeypatch) -> None:
    monkeypatch.setattr(export, "can_download_dataset", lambda _user: False)

    response = api.get("/api/export/dataset?stream=1")

    assert response.status_code == 403


def test_a_product_grant_carries_its_processes_and_leaves_other_products_processes_out(api, monkeypatch) -> None:
    async def _scoped(_user: Any, _owner: str) -> dict[str, set[str]]:
        return {"product": {"pr-1"}}

    monkeypatch.setattr(export, "owner_download_scope", _scoped)
    api.table(
        "productdocumentation",
        [_Rec(id="pr-1", productName="Indigo Shawl"), _Rec(id="pr-2", productName="Block Print")],
    )
    api.table(
        "process",
        [
            _Rec(id="p-1", name="Dyeing", productId="pr-1", steps=[]),
            _Rec(id="p-2", name="Printing", productId="pr-2", steps=[]),
        ],
    )

    response = api.get("/api/export/dataset?ownerId=owner-9")

    assert response.status_code == 200
    contents = "\n".join(entry.get("content", "") for entry in response.json()["files"])
    assert "Dyeing" in contents
    assert "Printing" not in contents
