from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.routes import (
    processes as process_routes,
    products as product_routes,
    workshops as workshop_routes,
)
from app.core.db import db
from app.schemas.records import (
    ProcessCreate,
    ProductCreate,
    WorkshopCreate,
)
from app.services import records as records_service

pytestmark = pytest.mark.anyio


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


async def _nothing_found(*_args: Any, **_kwargs: Any) -> None:
    return None


async def _no_rows(*_args: Any, **_kwargs: Any) -> list[Any]:
    return []


_NO_CRAFTS = SimpleNamespace(find_unique=_nothing_found, find_first=_nothing_found, find_many=_no_rows)


CALLER = SimpleNamespace(
    id="u-caller", name="R. Menon", email="r@example.org", role="DESIGNER"
)

STRANGER = SimpleNamespace(
    id="u-stranger", name="Someone Else", email="s@example.org", role="DESIGNER"
)


class _Table:
    def __init__(self, rows: list[Any] | None = None, raises: Exception | None = None) -> None:
        self.rows = rows or []
        self.raises = raises
        self.find_unique_calls: list[dict[str, Any]] = []
        self.create_calls: list[dict[str, Any]] = []

    async def find_unique(self, **kwargs: Any) -> Any:
        self.find_unique_calls.append(kwargs)
        where = kwargs.get("where") or {}
        for row in self.rows:
            if all(getattr(row, key, None) == value for key, value in where.items()):
                return row
        return None

    async def find_many(self, **kwargs: Any) -> list[Any]:
        return []

    async def create(self, **kwargs: Any) -> Any:
        self.create_calls.append(kwargs)
        if self.raises is not None:
            raise self.raises
        row = SimpleNamespace(id="new-row", **kwargs.get("data", {}))
        self.rows.append(row)
        return row


_UNIQUE_VIOLATION = RuntimeError(
    'Unique constraint failed on the fields: (`clientKey`)'
)


def _row(model_id: str, *, client_key: str | None, created_by: str = "u-caller") -> Any:
    return SimpleNamespace(
        id=model_id,
        clientKey=client_key,
        createdById=created_by,
        createdAt=datetime(2026, 9, 3, 10, 0, tzinfo=UTC),
        updatedAt=datetime(2026, 9, 3, 10, 0, tzinfo=UTC),
        status="PENDING",
        extraMetadata=None,
    )


async def test_a_seen_key_answers_with_the_row_the_first_create_made():
    stored = _row("p-1", client_key="k-1")
    table = _Table([stored])
    assert await records_service.client_key_replay(table, "k-1", user_id="u-caller") is stored


async def test_another_accounts_key_is_a_403_and_never_their_record():
    table = _Table([_row("p-1", client_key="k-1", created_by="u-caller")])
    with pytest.raises(HTTPException) as caught:
        await records_service.client_key_replay(table, "k-1", user_id=STRANGER.id)
    assert caught.value.status_code == 403
    assert "another account" in str(caught.value.detail)


async def test_a_lost_race_answers_with_the_winners_row():
    winner = _row("p-1", client_key="k-1")
    table = _Table([winner])
    answered = await records_service.client_key_replay_after_violation(
        table, "k-1", _UNIQUE_VIOLATION, user_id="u-caller"
    )
    assert answered is winner


_LOCATION = {
    "latitude": 23.24,
    "longitude": 69.66,
    "state": "Gujarat",
    "district": "Kachchh",
}


def _product_payload(**extra: Any) -> ProductCreate:
    return ProductCreate(
        craftName="Pottery",
        place="Bhuj",
        artisanName="Giriraj Prasad",
        productName="Bowl",
        location=_LOCATION,
        **extra,
    )


def _workshop_payload(**extra: Any) -> WorkshopCreate:
    return WorkshopCreate(
        title="Bhuj visit",
        place="Bhuj",
        date=datetime(2026, 9, 3, tzinfo=UTC),
        location=_LOCATION,
        **extra,
    )


def _process_payload(**extra: Any) -> ProcessCreate:
    return ProcessCreate(name="Throwing", productId="p-1", **extra)


async def test_the_product_route_answers_a_replay_without_reaching_a_single_gate(monkeypatch):
    stored = _row("p-1", client_key="k-1")
    table = _Table([stored])
    monkeypatch.setattr(db, "productdocumentation", table)
    monkeypatch.setattr(db, "craft", _NO_CRAFTS)
    monkeypatch.setattr(db, "craftspelling", _NO_CRAFTS)

    async def _must_not_run(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a replay reached a write gate")

    monkeypatch.setattr(product_routes, "attach_location", _must_not_run)
    monkeypatch.setattr(product_routes, "enforce_workshop_submission", _must_not_run)
    monkeypatch.setattr(product_routes, "assert_payload_workshop", _must_not_run)

    answered = await product_routes.create_product(
        _product_payload(clientKey="k-1"), current_user=CALLER
    )
    assert answered["id"] == "p-1"
    assert table.create_calls == []


async def test_the_workshop_route_answers_a_replay_and_writes_neither_roster(monkeypatch):
    stored = _row("w-1", client_key="k-3")
    table = _Table([stored])
    monkeypatch.setattr(db, "workshop", table)

    async def _must_not_run(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a replay reached a roster write")

    monkeypatch.setattr(workshop_routes, "attach_location", _must_not_run)
    monkeypatch.setattr(workshop_routes, "replace_workshop_artisans", _must_not_run)
    monkeypatch.setattr(workshop_routes, "replace_workshop_crafts", _must_not_run)

    async def _no_relations(rows: Any, relations: Any) -> None:
        return None

    monkeypatch.setattr(workshop_routes, "hydrate_relations", _no_relations)

    answered = await workshop_routes.create_workshop(
        _workshop_payload(clientKey="k-3", artisanIds=["a-1"], craftIds=["c-1"]),
        current_user=CALLER,
    )
    assert answered["id"] == "w-1"
    assert table.create_calls == []


async def test_the_process_route_answers_a_replay_and_writes_no_steps(monkeypatch):
    stored = _row("pr-1", client_key="k-4")
    stored.steps = [SimpleNamespace(id="st-1", sortOrder=0, name="Throwing", notes=None)]
    table = _Table([stored])
    monkeypatch.setattr(db, "process", table)

    async def _must_not_run(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a replay reached the step planner")

    monkeypatch.setattr(process_routes, "require_record", _must_not_run)
    monkeypatch.setattr(process_routes, "_apply_steps", _must_not_run)

    async def _no_relations(rows: Any, relations: Any) -> None:
        return None

    async def _hydrate(process: Any, viewer: Any) -> dict[str, Any]:
        return {"id": process.id, "steps": [{"id": step.id} for step in process.steps]}

    monkeypatch.setattr(process_routes, "hydrate_relations", _no_relations)
    monkeypatch.setattr(process_routes, "_hydrate", _hydrate)

    answered = await process_routes.create_process(
        _process_payload(clientKey="k-4", steps=[{"name": "Throwing"}]), current_user=CALLER
    )
    assert answered["id"] == "pr-1"
    assert answered["steps"] == [{"id": "st-1"}], "the FIRST landing's step ids, not a second set"
    assert table.create_calls == []


async def test_a_replay_of_someone_elses_key_is_refused_by_the_route_too(monkeypatch):
    table = _Table([_row("p-1", client_key="k-1", created_by="u-caller")])
    monkeypatch.setattr(db, "productdocumentation", table)
    monkeypatch.setattr(db, "craft", _NO_CRAFTS)
    monkeypatch.setattr(db, "craftspelling", _NO_CRAFTS)
    with pytest.raises(HTTPException) as caught:
        await product_routes.create_product(
            _product_payload(clientKey="k-1"), current_user=STRANGER
        )
    assert caught.value.status_code == 403
    assert table.create_calls == []


async def test_a_key_that_loses_the_index_race_is_answered_not_five_hundred(monkeypatch):
    winner = _row("p-1", client_key="k-1")

    class _RacingTable(_Table):
        async def create(self, **kwargs: Any) -> Any:
            self.create_calls.append(kwargs)
            self.rows.append(winner)
            raise _UNIQUE_VIOLATION

    table = _RacingTable()
    monkeypatch.setattr(db, "productdocumentation", table)
    monkeypatch.setattr(db, "craft", _NO_CRAFTS)
    monkeypatch.setattr(db, "craftspelling", _NO_CRAFTS)

    async def _passthrough(data: dict[str, Any]) -> dict[str, Any]:
        return data

    async def _noop(*args: Any, **kwargs: Any) -> Any:
        return None

    monkeypatch.setattr(product_routes, "attach_location", _passthrough)
    monkeypatch.setattr(product_routes, "enforce_workshop_submission", _noop)
    monkeypatch.setattr(product_routes, "assert_payload_workshop", _noop)

    answered = await product_routes.create_product(
        _product_payload(clientKey="k-1"), current_user=CALLER
    )
    assert answered["id"] == "p-1"
    assert len(table.create_calls) == 1


async def test_a_create_that_fails_for_any_other_reason_still_fails(monkeypatch):
    table = _Table(raises=RuntimeError("could not connect"))
    monkeypatch.setattr(db, "productdocumentation", table)
    monkeypatch.setattr(db, "craft", _NO_CRAFTS)
    monkeypatch.setattr(db, "craftspelling", _NO_CRAFTS)

    async def _passthrough(data: dict[str, Any]) -> dict[str, Any]:
        return data

    async def _noop(*args: Any, **kwargs: Any) -> Any:
        return None

    monkeypatch.setattr(product_routes, "attach_location", _passthrough)
    monkeypatch.setattr(product_routes, "enforce_workshop_submission", _noop)
    monkeypatch.setattr(product_routes, "assert_payload_workshop", _noop)

    with pytest.raises(RuntimeError, match="could not connect"):
        await product_routes.create_product(
            _product_payload(clientKey="k-1"), current_user=CALLER
        )


def test_the_update_schemas_refuse_a_key_outright():
    from app.schemas.records import ProductUpdate, WorkshopUpdate

    for model in (ProductUpdate, WorkshopUpdate):
        with pytest.raises(ValidationError, match="extra_forbidden"):
            model(clientKey="k-1")
