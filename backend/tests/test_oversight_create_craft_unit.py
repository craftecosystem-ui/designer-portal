import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.routes import design_workshop_oversight as routes
from app.schemas.design_workshop_oversight import DesignWorkshopOversightCreateIn
from app.services import craft_master

IKAT = SimpleNamespace(id="craft-ikat", name="Sambalpuri Ikat", status="ACTIVE")
RETIRED = SimpleNamespace(id="craft-old", name="Old Craft", status="MERGED")


class _Crafts:
    async def find_unique(self, where):
        return {IKAT.id: IKAT, RETIRED.id: RETIRED}.get(where["id"])


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch):
    calls: dict = {}

    async def _open(*, actor, columns, designer_id, designer_ids, seeded):
        calls["columns"] = dict(columns)
        calls["seeded"] = dict(seeded)
        return SimpleNamespace(id="w1")

    async def _match(client, text):
        return IKAT if text.strip().lower() in {"ikat", "sambalpuri ikat"} else None

    monkeypatch.setattr(routes, "open_design_workshop", _open)
    monkeypatch.setattr(routes, "workshop_summary", lambda record: {"id": record.id})
    monkeypatch.setattr(routes, "db", SimpleNamespace(craft=_Crafts()))
    monkeypatch.setattr(craft_master, "match_craft_name", _match)
    return calls


def _create(**body):
    payload = DesignWorkshopOversightCreateIn(title="Bargarh Ikat 2026", **body)
    actor = SimpleNamespace(id="u-ministry", role="MINISTRY_ADMIN")
    return asyncio.run(routes.open_workshop_from_oversight(payload, current_user=actor))


def test_a_craft_that_is_not_active_is_refused_before_anything_is_opened(opened):
    with pytest.raises(HTTPException) as refused:
        _create(craftId=RETIRED.id)
    assert refused.value.status_code == 422
    assert "columns" not in opened
