from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from app.services.data_explorer import reach

W = "w1"


def _m(mid: str, size: int, **links: Any) -> dict[str, Any]:
    row = {
        "id": mid, "sizeBytes": size, "workshopId": None, "craftId": None, "artisanId": None, "productId": None,
        "toolId": None, "questionnaireInterviewId": None, "linkedRecordType": None, "linkedRecordId": None,
    }
    row.update(links)
    return row


MEDIA = [
    _m("misc", 1, workshopId=W),
    _m("craft", 2, craftId="c1"),
    _m("a1-own", 4, artisanId="a1"),
    _m("a1-tagged", 8, linkedRecordType="artisan", linkedRecordId="a1"),
    _m("a1-typed-elsewhere", 16, artisanId="a1", linkedRecordType="product", linkedRecordId="p1"),
    _m("product", 32, productId="p1"),
    _m("process", 64, linkedRecordType="process", linkedRecordId="pr1"),
    _m("step", 128, linkedRecordType="processstep", linkedRecordId="s1"),
    _m("tool", 256, toolId="t1"),
    _m("orphan-tool", 512, toolId="t9", workshopId=W),
    _m("talk", 1024, questionnaireInterviewId="i1"),
    _m("a2-own", 2048, artisanId="a2"),
    _m("other-workshop-product", 4096, productId="p2"),
]


def _fake_db(monkeypatch: pytest.MonkeyPatch, hidden: dict[str, set[str]] | None = None) -> list[str]:
    hidden = hidden or {}
    statements: list[str] = []

    async def query_raw(sql: str, *_args: Any) -> list[dict[str, Any]]:
        statements.append(sql)
        if sql == reach._WORKSHOP_ARTISANS_SQL:
            return [{"workshopId": W, "artisanId": "a2"}]
        if sql == reach._WORKSHOP_CRAFTS_SQL:
            return [{"workshopId": W, "craftId": "c1"}]
        if sql == reach._FILED_TOOLS_SQL:
            return [{"id": "t9", "workshopId": W, "artisanId": "a9", "links": []}]
        if sql == reach._ARTISANS_SQL:
            return [
                {"id": "a1", "workshopId": W, "craftId": "c1", "craftExists": True},
                {"id": "a2", "workshopId": None, "craftId": None, "craftExists": False},
                {"id": "a9", "workshopId": None, "craftId": None, "craftExists": False},
            ]
        if sql == reach._PRODUCTS_SQL:
            return [
                {"id": "p1", "artisanId": "a1", "workshopId": None},
                {"id": "p2", "artisanId": "a1", "workshopId": "elsewhere"},
            ]
        if sql == reach._PROCESSES_SQL:
            return [{"id": "pr1", "productId": "p1"}]
        if sql == reach._STEPS_SQL:
            return [{"id": "s1", "processId": "pr1"}]
        if sql == reach._TOOLS_SQL:
            return [{"id": "t1", "workshopId": "elsewhere", "linkedArtisan": "a1"},
                    {"id": "t9", "workshopId": W, "linkedArtisan": "a9"}]
        if sql == reach._INTERVIEWS_SQL:
            return [{"interviewId": "i1", "artisanId": "a2"}]
        if sql == reach._MEDIA_SQL:
            return MEDIA
        raise AssertionError(sql)

    class _Delegate:
        def __init__(self, kind: str) -> None:
            self.kind = kind

        async def group_by(self, **kwargs: Any) -> list[dict[str, Any]]:
            statements.append(self.kind)
            ids = kwargs["where"]["AND"][0]["id"]["in"]
            return [{"id": i} for i in ids if i not in hidden.get(self.kind, set())]

    fake = SimpleNamespace(
        query_raw=query_raw,
        artisan=_Delegate("artisan"),
        productdocumentation=_Delegate("product"),
        process=_Delegate("process"),
        tooldocumentation=_Delegate("tool"),
        questionnaireinterview=_Delegate("interview"),
        mediafile=_Delegate("media"),
    )
    monkeypatch.setattr(reach, "db", fake)
    return statements


BROWSER = SimpleNamespace()
OPEN = SimpleNamespace(records={}, media={})


def _totals(segs: list[str], keys: list[str], scope: Any = OPEN) -> Any:
    return asyncio.run(reach.workshop_totals(segs, keys, scope, BROWSER))


def test_hidden_records_and_files_drop_out(monkeypatch):
    _fake_db(monkeypatch, {"product": {"p1"}, "media": {"tool"}, "tool": {"t9"}})
    restricted = SimpleNamespace(records={"createdById": "u1"}, media={"uploadedById": "u1"})
    artisan = ["by-workshop", W, "crafts", "c1", "artisans", "a1"]
    assert _totals(artisan, ["products", "tools"], restricted) == {"products": (0, 0), "tools": (0, 0)}
    assert reach.NO_CRAFT in _totals(["by-workshop", W], [reach.NO_CRAFT], restricted)
    assert _totals(["by-workshop", W, "crafts", reach.NO_CRAFT], ["a9"], restricted) == {"a9": (0, 0)}
