from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from app.api.routes import data_browser, search
from app.api.routes.data_browser import Scope


class Row(SimpleNamespace):
    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)
        return None


def _match(row: Any, where: dict[str, Any]) -> bool:
    for key, wanted in (where or {}).items():
        if key == "AND":
            if not all(_match(row, part) for part in wanted):
                return False
            continue
        value = getattr(row, key, None)
        if isinstance(wanted, dict) and "in" in wanted:
            if value not in wanted["in"]:
                return False
        elif value != wanted:
            return False
    return True


class Table:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.calls = 0

    async def find_first(self, where: dict[str, Any] | None = None, **_: Any) -> Any:
        self.calls += 1
        return next((r for r in self.rows if _match(r, where or {})), None)

    async def find_unique(self, where: dict[str, Any], **_: Any) -> Any:
        return await self.find_first(where=where)

    async def find_many(self, where: dict[str, Any] | None = None, **_: Any) -> list[Any]:
        self.calls += 1
        return [r for r in self.rows if _match(r, where or {})]


def _db(monkeypatch: pytest.MonkeyPatch, **tables: list[Any]) -> SimpleNamespace:
    names = ("workshop", "workshopcraft", "workshopartisan", "designworkshop", "artisan", "craft")
    fake = SimpleNamespace(**{name: Table(tables.get(name, [])) for name in names})
    monkeypatch.setattr(data_browser, "db", fake)
    return fake


DW = Scope(records={}, media={}, design_workshops=True)
NO_DW = Scope(records={}, media={}, design_workshops=False)


def test_without_design_workshops_the_workshop_tree_stays_the_default():
    shown = data_browser._taxonomies_for(NO_DW, legacy=True)
    assert [t["id"] for t in shown] == ["by-workshop", "by-uploader", "by-type"]
    assert shown[0]["default"]
    only_types = data_browser._taxonomies_for(NO_DW, legacy=False)
    assert [(t["id"], t["default"]) for t in only_types] == [("by-type", True)]


def test_a_craft_with_no_legacy_workshop_is_located_through_its_design_workshop(monkeypatch):
    _db(monkeypatch, designworkshop=[Row(id="dw1", craftId="c1", deletedAt=None)])
    assert asyncio.run(data_browser._locate_path("craft", "c1", DW)) == "by-design-workshop/dw1"
    assert asyncio.run(data_browser._locate_path("craft", "c1", NO_DW)) is None


def test_locate_says_when_a_record_cannot_be_located_and_offers_its_page(monkeypatch):
    _db(monkeypatch, craft=[Row(id="c9")])
    monkeypatch.setattr(data_browser, "_scope_for", lambda _user: _done(DW))
    answer = asyncio.run(data_browser.data_locate(type="craft", id="c9", current_user=Row(id="u")))
    assert answer == {"path": None, "locatable": False, "record": {"kind": "craft", "id": "c9"}}
    gone = asyncio.run(data_browser.data_locate(type="craft", id="nope", current_user=Row(id="u")))
    assert gone == {"path": None, "locatable": False, "record": None}


async def _done(value: Any) -> Any:
    return value


def test_search_never_offers_open_in_data_without_dataset_access(monkeypatch):
    monkeypatch.setattr(search, "can_download_dataset", lambda _user: False)
    groups = [{"type": "crafts", "items": [{"id": "c1", "local": True}]}]
    asyncio.run(search.mark_locatable(Row(id="u"), groups))
    assert groups[0]["items"][0]["locatable"] is False
