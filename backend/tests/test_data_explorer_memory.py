from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.api.routes import data_explorer


class _Views:
    def __init__(self, row: Any) -> None:
        self.row = row

    async def find_unique(self, **_kwargs: Any) -> Any:
        return self.row


def _row(owner: str, shared: bool) -> Any:
    from datetime import UTC, datetime

    now = datetime(2026, 11, 5, tzinfo=UTC)
    return SimpleNamespace(
        id="v1", ownerId=owner, name="Tables", path="by-workshop/w1", state={"view": "tables"},
        shared=shared, owner=SimpleNamespace(name="Asha"), createdAt=now, updatedAt=now,
    )


def _open(monkeypatch: pytest.MonkeyPatch, row: Any, visible: bool, user: str) -> Any:
    monkeypatch.setattr(data_explorer, "db", SimpleNamespace(datasavedview=_Views(row)))

    async def scope(_user: Any) -> Any:
        return SimpleNamespace(records={}, media={})

    async def level(path: str, _scope: Any) -> Any:
        if not visible:
            raise HTTPException(status_code=404, detail="Unknown data path")
        return [], None

    browser = SimpleNamespace(_scope_for=scope, _list_level=level)
    monkeypatch.setattr(data_explorer, "_browser", lambda: browser)
    return asyncio.run(data_explorer.read_view("v1", current_user=SimpleNamespace(id=user)))


def test_a_view_opens_for_its_owner_or_for_anyone_who_sees_the_shared_folder(monkeypatch):
    assert _open(monkeypatch, _row("me", False), False, "me")["mine"] is True
    assert _open(monkeypatch, _row("me", True), True, "you")["mine"] is False
    for shared, visible in ((False, True), (True, False)):
        with pytest.raises(HTTPException) as refused:
            _open(monkeypatch, _row("me", shared), visible, "you")
        assert refused.value.status_code == 404
    with pytest.raises(HTTPException):
        _open(monkeypatch, None, True, "me")
