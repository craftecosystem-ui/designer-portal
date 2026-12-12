from __future__ import annotations

import asyncio

import pytest
import pytest_asyncio
from conftest import needs_db
from search_support import document, index_world, new_stamp, seed

from app.core.db import db
from app.services import search_indexer

pytestmark = [needs_db, pytest.mark.asyncio(loop_scope="module")]


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def world():
    await db.connect()
    try:
        w = await seed(new_stamp())
        await index_world(w)
        yield w
    finally:
        await db.disconnect()


async def _clear_queue() -> None:
    await db.execute_raw('DELETE FROM "SearchIndexQueue"')


async def _queued() -> set[tuple[str, str]]:
    rows = await db.query_raw('SELECT "entityType", "entityId" FROM "SearchIndexQueue"')
    return {(r["entityType"], r["entityId"]) for r in rows}


async def _drain_all() -> None:
    while await search_indexer.drain(batch=500):
        pass


async def test_a_delete_removes_the_document_at_once(world):
    craft = await db.craft.create(data={"name": f"Short lived {world.stamp}"})
    await search_indexer.index_one("crafts", craft.id)
    assert await document("crafts", craft.id) is not None
    await _clear_queue()
    await db.craft.delete(where={"id": craft.id})
    assert await document("crafts", craft.id) is None
    assert ("crafts", craft.id) not in await _queued()


async def test_a_link_change_reaches_the_artisan_and_its_dependents(world):
    assert (await document("products", world.product_body.id))["shareable"] is False
    await _clear_queue()
    await db.crossportalartisanlink.create(
        data={
            "artisanId": world.unlinked.id,
            "remoteArtisanId": f"fr2-{world.stamp}",
            "matchedBy": "PEHCHAN",
        }
    )
    assert ("artisans", world.unlinked.id) in await _queued()
    await _drain_all()
    assert (await document("artisans", world.unlinked.id))["shareable"] is True
    assert (await document("products", world.product_body.id))["shareable"] is True

    await db.crossportalartisanlink.delete(where={"artisanId": world.unlinked.id})
    await _drain_all()
    assert (await document("artisans", world.unlinked.id))["shareable"] is False
    assert (await document("products", world.product_body.id))["shareable"] is False


async def test_soft_deleting_a_design_workshop_removes_its_document(world):
    from datetime import UTC, datetime

    assert await document("designWorkshops", world.dw_professor.id) is not None
    await _clear_queue()
    await db.designworkshop.update(
        where={"id": world.dw_professor.id}, data={"deletedAt": datetime.now(UTC)}
    )
    await _drain_all()
    assert await document("designWorkshops", world.dw_professor.id) is None


async def test_a_drain_keeps_what_it_read_until_it_has_built_it(world, monkeypatch):
    await _clear_queue()
    await search_indexer.enqueue("crafts", world.craft.id)

    async def dies(*_a, **_k):
        raise asyncio.CancelledError

    monkeypatch.setattr(search_indexer, "index_one", dies)
    with pytest.raises(asyncio.CancelledError):
        await search_indexer.drain()
    assert ("crafts", world.craft.id) in await _queued()
    monkeypatch.undo()
    await _drain_all()
    assert await _queued() == set()


async def test_a_failed_build_is_queued_again_and_the_rest_cleared(world, monkeypatch):
    await _clear_queue()
    await search_indexer.enqueue("crafts", world.craft.id)
    await search_indexer.enqueue("crafts", world.other_craft.id)
    real = search_indexer.index_one

    async def one_fails(entity_type, entity_id):
        if entity_id == world.craft.id:
            raise RuntimeError("build failed")
        return await real(entity_type, entity_id)

    monkeypatch.setattr(search_indexer, "index_one", one_fails)
    assert await search_indexer.drain() == 2
    assert await _queued() == {("crafts", world.craft.id)}
    monkeypatch.undo()
    await _drain_all()
