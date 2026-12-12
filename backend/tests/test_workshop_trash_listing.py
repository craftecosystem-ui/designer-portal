from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.api.routes import design_workshops as routes

NON_ADMIN_TIERS = (
    "CROWDSOURCE_VOLUNTEER",
    "FIELD_CONTRIBUTOR",
    "RESEARCHER",
    "DESIGNER",
    "INSPECTOR",
    "PROFESSOR",
)
DELETED_AT = datetime(2026, 8, 26, 9, 30, tzinfo=UTC)


def _user(role: str) -> SimpleNamespace:
    return SimpleNamespace(id=f"u-{role.lower()}", email=f"{role.lower()}@example.test", role=role)


def _row(rid: str, *, deleted_at: datetime | None = None, deleted_by: str | None = None) -> Any:
    return SimpleNamespace(
        id=rid,
        title=f"Workshop {rid}",
        templateId="default",
        status="DRAFT",
        workshopCode=None,
        workshopKind=None,
        scheme=None,
        craftName=None,
        clusterName=None,
        state=None,
        district=None,
        venue=None,
        startDate=None,
        endDate=None,
        designerName=None,
        implementingAgency=None,
        sponsor=None,
        notes=None,
        workshopId=None,
        createdById="u-admin",
        createdAt=None,
        updatedAt=None,
        deletedAt=deleted_at,
        deletedById=deleted_by,
        dictationConsent="NOT_RECORDED",
        dictationConsentAt=None,
        dictationConsentById=None,
        reviewNotes=None,
        reviewedById=None,
        reviewedAt=None,
        submissionRound=0,
    )


class _Table:
    def __init__(self, rows: list[Any]) -> None:
        self.rows = rows
        self.finds: list[dict[str, Any]] = []
        self.counts: list[dict[str, Any]] = []

    async def count(self, where: dict[str, Any]) -> int:
        self.counts.append(where)
        return len(self.rows)

    async def find_many(self, **kwargs: Any) -> list[Any]:
        self.finds.append(kwargs)
        take = kwargs.get("take")
        skip = kwargs.get("skip") or 0
        return self.rows[skip : skip + take] if take else self.rows


class _Db:
    def __init__(self, workshops: list[Any], accounts: list[Any] | None = None) -> None:
        self.designworkshop = _Table(workshops)
        self.user = _Table(accounts or [])


@pytest.fixture
def stub(monkeypatch: pytest.MonkeyPatch):
    def install(workshops: list[Any], accounts: list[Any] | None = None) -> _Db:
        fake = _Db(workshops, accounts)
        monkeypatch.setattr(routes, "db", fake)
        return fake

    return install


async def _list(user: SimpleNamespace, **kwargs: Any) -> dict[str, Any]:
    return await routes.list_design_workshops(
        page=kwargs.pop("page", 1), pageSize=kwargs.pop("pageSize", 20), current_user=user, **kwargs
    )


@pytest.mark.parametrize("role", NON_ADMIN_TIERS)
@pytest.mark.parametrize("flag", ["deletedOnly", "includeDeleted"])
async def test_only_an_admin_may_ask_for_deleted_workshops(stub, role, flag):
    fake = stub([_row("w1", deleted_at=DELETED_AT)])
    with pytest.raises(HTTPException) as raised:
        await _list(_user(role), **{flag: True})
    assert raised.value.status_code == 403
    assert raised.value.detail == "Admin access required"
    assert fake.designworkshop.counts == [] and fake.designworkshop.finds == [], (
        "the trash was refused only after it had been read out of the database"
    )


async def test_the_default_list_still_hides_deleted_rows(stub):
    fake = stub([_row("w1")])
    await _list(_user("ADMIN"))
    assert fake.designworkshop.finds[0]["where"]["deletedAt"] is None
