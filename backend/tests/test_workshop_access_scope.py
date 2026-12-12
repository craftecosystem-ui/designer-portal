from types import SimpleNamespace
from typing import Any

import pytest

from app.services import workshop_access


@pytest.fixture
def anyio_backend():
    return "asyncio"


def row(
    workshop_id: str,
    user_id: str,
    status: str = "GRANTED",
    assigned_by: str | None = None,
    level: str = "CONTRIBUTE",
) -> Any:
    return SimpleNamespace(
        workshopId=workshop_id, userId=user_id, status=status, assignedById=assigned_by, accessLevel=level
    )


class _Assignments:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.queries: list[dict[str, Any]] = []

    async def find_many(self, where: dict[str, Any] | None = None) -> list[Any]:
        self.queries.append(where or {})
        if not where:
            return list(self.rows)
        return [r for r in self.rows if all(getattr(r, key) == value for key, value in where.items())]


@pytest.fixture
def table(monkeypatch):
    def install(rows: list[Any]) -> _Assignments:
        assignments = _Assignments(rows)
        monkeypatch.setattr(workshop_access, "db", SimpleNamespace(workshopassignment=assignments))
        return assignments

    return install


DESIGNER = SimpleNamespace(id="designer", role="DESIGNER")
@pytest.mark.anyio
async def test_a_curated_roster_this_account_is_not_on_is_the_only_thing_excluded(table):
    table(
        [
            row("someone-elses", "other", assigned_by="boss"),
            row("mine", "designer", assigned_by="boss"),
            row("mine", "other", assigned_by="boss"),
        ]
    )
    assert await workshop_access.unreachable_workshop_ids(DESIGNER) == ["someone-elses"]


@pytest.mark.anyio
async def test_a_view_only_grant_on_a_curated_workshop_is_not_reachable_for_a_save(table):
    table(
        [
            row("view-only", "designer", assigned_by="boss", level="VIEW"),
            row("view-only", "other", assigned_by="boss"),
        ]
    )
    assert await workshop_access.unreachable_workshop_ids(DESIGNER) == ["view-only"]
    assert await workshop_access.unreachable_workshop_ids(DESIGNER, "CONTRIBUTE") == ["view-only"]
    assert await workshop_access.accessible_workshops_where(DESIGNER) == {"id": {"not_in": ["view-only"]}}


@pytest.mark.anyio
async def test_a_pending_request_of_my_own_does_not_open_a_curated_workshop(table):
    table([row("curated", "other", assigned_by="boss"), row("curated", "designer", status="PENDING")])
    assert await workshop_access.unreachable_workshop_ids(DESIGNER) == ["curated"]


@pytest.mark.anyio
async def test_a_revoked_row_of_my_own_does_not_keep_a_curated_workshop_open(table):
    table([row("curated", "other", assigned_by="boss"), row("curated", "designer", status="REVOKED")])
    assert await workshop_access.unreachable_workshop_ids(DESIGNER) == ["curated"]


@pytest.mark.anyio
async def test_the_clause_excludes_by_id_and_is_sorted(table):
    table(
        [
            row("zeta", "other", assigned_by="boss"),
            row("alpha", "other", assigned_by="boss"),
        ]
    )
    assert await workshop_access.accessible_workshops_where(DESIGNER) == {"id": {"not_in": ["alpha", "zeta"]}}
