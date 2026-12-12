from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.routes import media as media_routes

VIEWER = SimpleNamespace(id="user-designer", role="DESIGNER", canDownloadDataset=False)


class _Table:
    def __init__(self, rows):
        self.rows = rows
        self.asked: list[dict] = []

    async def find_many(self, where=None, include=None, **_kwargs):
        self.asked.append({"where": where, "include": include})
        wanted = set(where["id"]["in"])
        return [row for row in self.rows if row.id in wanted]


def _install(monkeypatch, rows):
    table = _Table(rows)
    monkeypatch.setattr(media_routes, "db", SimpleNamespace(mediafile=table))
    calls: list[tuple[list, object]] = []

    async def fake_public(found, viewer=None, **_kwargs):
        calls.append((list(found), viewer))
        return [{"id": row.id, "encodedFor": getattr(viewer, "id", None)} for row in found]

    monkeypatch.setattr(media_routes, "_public", fake_public)
    return table, calls


async def test_more_than_the_bound_is_refused_with_a_sentence(monkeypatch):
    _install(monkeypatch, [])
    too_many = ",".join(f"m{i}" for i in range(media_routes.MEDIA_BATCH_MAX + 1))
    with pytest.raises(HTTPException) as refused:
        await media_routes.get_media_batch(ids=too_many, current_user=VIEWER)
    assert refused.value.status_code == 422
    assert str(media_routes.MEDIA_BATCH_MAX) in str(refused.value.detail)
