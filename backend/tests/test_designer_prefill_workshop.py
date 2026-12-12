from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.api.routes import design_workshops as routes
from app.services import design_workshop_oversight as oversight, designers
from app.services.designers import PROFILE_FIELDS


class _Profiles:
    def __init__(self, by_user: dict[str, object]) -> None:
        self.by_user = by_user
        self.includes: list[dict | None] = []

    async def find_unique(self, where: dict, include: dict | None = None) -> object | None:
        self.includes.append(include)
        return self.by_user.get(where["userId"])


def _profile(
    location: object | None = None, account_name: str = "", **columns: Any
) -> SimpleNamespace:
    row = dict.fromkeys(PROFILE_FIELDS)
    row["phoneCountryCode"] = "+91"
    row.update(columns)
    return SimpleNamespace(**row, location=location, user=SimpleNamespace(name=account_name))


def _use(monkeypatch: pytest.MonkeyPatch, by_user: dict[str, object]) -> _Profiles:
    table = _Profiles(by_user)
    monkeypatch.setattr(designers, "db", SimpleNamespace(designerprofile=table))
    return table


def _workshop(designer_name: str = "", creator: str = "admin") -> SimpleNamespace:
    return SimpleNamespace(id="w1", designerName=designer_name, createdById=creator)


def _viewers(monkeypatch: pytest.MonkeyPatch, user_ids: list[str]) -> None:
    async def viewer_rows(_workshop_id: str) -> list[dict[str, Any]]:
        return [{"userId": uid, "name": uid} for uid in user_ids]

    monkeypatch.setattr(oversight.design_workshop_viewers, "viewer_rows", viewer_rows)


async def test_the_lead_designer_is_the_source(monkeypatch):
    _use(
        monkeypatch,
        {
            "lead": _profile(displayName="Rashmi Mohanty", institution="NID"),
            "other": _profile(displayName="Somebody Else"),
            "admin": _profile(displayName="The Admin"),
        },
    )
    _viewers(monkeypatch, ["lead", "other"])
    designer_id, values = await oversight.designer_prefill_for_workshop(_workshop("Rashmi Mohanty"))
    assert designer_id == "lead"
    assert values["designerInstitution"] == "NID"


async def test_the_one_named_designer_is_the_source_when_no_lead_is_known(monkeypatch):
    _use(monkeypatch, {"solo": _profile(institution="NIFT"), "admin": _profile(institution="IIT")})
    _viewers(monkeypatch, ["solo", "admin"])
    designer_id, values = await oversight.designer_prefill_for_workshop(_workshop(""))
    assert designer_id == "solo"
    assert values["designerInstitution"] == "NIFT"


async def test_the_creator_is_the_source_otherwise(monkeypatch):
    _use(monkeypatch, {"admin": _profile(institution="IIT Kharagpur")})
    _viewers(monkeypatch, ["a", "b"])
    designer_id, values = await oversight.designer_prefill_for_workshop(
        _workshop("", creator="admin")
    )
    assert designer_id == "admin"
    assert values["designerInstitution"] == "IIT Kharagpur"


async def test_the_route_refuses_what_the_workshop_loader_refuses(monkeypatch):
    from fastapi import HTTPException

    async def load(_workshop_id: str, _user: Any) -> object:
        raise HTTPException(status_code=404, detail="Not found")

    monkeypatch.setattr(routes, "load_workshop_or_404", load)
    with pytest.raises(HTTPException) as caught:
        await routes.get_designer_prefill("w1", current_user="me")
    assert caught.value.status_code == 404
