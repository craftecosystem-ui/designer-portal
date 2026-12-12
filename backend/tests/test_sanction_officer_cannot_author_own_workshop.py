from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.services import design_workshops

GUARD = design_workshops._refuse_if_the_officer_is_authoring_what_they_sanctioned

OFFICER = "officer-1"
WORKSHOP = "workshop-1"


def _officer(role: str = "ASSISTANT_DIRECTOR", user_id: str = OFFICER) -> Any:
    return SimpleNamespace(id=user_id, role=role, email="officer@example.gov")


def _workshop(created_by: str | None = OFFICER) -> Any:
    return SimpleNamespace(id=WORKSHOP, createdById=created_by, deletedAt=None)


def _order(created_by: str = OFFICER) -> Any:
    return SimpleNamespace(id="order-1", designWorkshopId=WORKSHOP, createdById=created_by)


class _FakeSanctionOrders:
    def __init__(self, row: Any) -> None:
        self.row = row
        self.calls: list[dict[str, Any]] = []

    async def find_unique(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self.row


@pytest.fixture
def db_with_order(monkeypatch):
    def _install(order: Any) -> _FakeSanctionOrders:
        fake = _FakeSanctionOrders(order)
        monkeypatch.setattr(
            design_workshops, "db", SimpleNamespace(sanctionorder=fake), raising=True
        )
        return fake

    return _install


async def _raises_403(*args: Any, **kwargs: Any) -> HTTPException:
    with pytest.raises(HTTPException) as caught:
        await GUARD(*args, **kwargs)
    assert caught.value.status_code == 403
    return caught.value


@pytest.mark.parametrize("role", ["ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN"])
async def test_every_tier_that_can_record_an_order_is_refused_the_write(
    role: str, db_with_order
) -> None:
    db_with_order(_order())
    problem = await _raises_403(_workshop(), _officer(role), for_edit=True)
    assert "author" in problem.detail.lower()


async def test_an_admin_who_records_an_order_is_refused_by_the_same_clause(db_with_order) -> None:
    db_with_order(_order())
    await _raises_403(_workshop(), _officer("ADMIN"), for_edit=True)
