from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas.designers import DesignerProfileUpdate
from app.schemas.records import ArtisanUpdate
from app.services import (
    designers as designer_service,
    identity as identity_service,
    records as record_service,
)
from app.services.designers import PROFILE_FIELDS, profile_payload, update_profile
from app.services.records import attach_location

BAGRU = {"latitude": 26.8137, "longitude": 75.545}
USER_ID = "user-latha"


class _LocationTable:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []

    async def create(self, data: dict[str, Any]) -> SimpleNamespace:
        self.created.append(dict(data))
        row = SimpleNamespace(
            id=f"loc-{len(self.created)}",
            createdAt=datetime(2026, 8, 29, 9, 0, tzinfo=UTC),
            updatedAt=datetime(2026, 8, 29, 9, 0, tzinfo=UTC),
        )
        for key, value in data.items():
            setattr(row, key, value)
        return row


class _ProfileTable:
    def __init__(self, locations: _LocationTable) -> None:
        self.rows: dict[str, dict[str, Any]] = {}
        self.locations = locations
        self.calls: list[dict[str, Any]] = []

    async def upsert(
        self, where: dict[str, Any], data: dict[str, Any], include: dict[str, Any] | None = None
    ) -> SimpleNamespace:
        self.calls.append({"where": where, "data": data, "include": include})
        user_id = where["userId"]
        stored = self.rows.get(user_id)
        if stored is None:
            create = dict(data["create"])
            create.pop("user", None)
            stored = {"id": f"profile-{user_id}", "userId": user_id, **create}
            self.rows[user_id] = stored
        else:
            stored.update(data["update"])
        return self._row(stored, include)

    async def find_unique(
        self, where: dict[str, Any], include: dict[str, Any] | None = None
    ) -> SimpleNamespace | None:
        self.calls.append({"where": where, "include": include})
        if "userId" not in where:
            return None
        stored = self.rows.get(where["userId"])
        return None if stored is None else self._row(stored, include)

    def _row(self, stored: dict[str, Any], include: dict[str, Any] | None) -> SimpleNamespace:
        row = SimpleNamespace(
            id=stored["id"],
            userId=stored["userId"],
            locationId=stored.get("locationId"),
            createdAt=datetime(2026, 8, 20, 12, 0, tzinfo=UTC),
            updatedAt=datetime(2026, 8, 29, 9, 0, tzinfo=UTC),
        )
        for key in PROFILE_FIELDS:
            setattr(row, key, stored.get(key))
        if include and include.get("location"):
            row.location = self._location(stored.get("locationId"))
        if include and include.get("user"):
            row.user = SimpleNamespace(name="Latha Rao")
        return row

    def _location(self, location_id: str | None) -> SimpleNamespace | None:
        for index, data in enumerate(self.locations.created, start=1):
            if f"loc-{index}" != location_id:
                continue
            row = SimpleNamespace(id=location_id)
            for key, value in data.items():
                setattr(row, key, value)
            return row
        return None


class _Db:
    def __init__(self) -> None:
        self.location = _LocationTable()
        self.designerprofile = _ProfileTable(self.location)


@pytest.fixture()
def db(monkeypatch: pytest.MonkeyPatch) -> _Db:
    stub = _Db()
    monkeypatch.setattr(record_service, "db", stub)
    monkeypatch.setattr(designer_service, "db", stub)
    monkeypatch.setattr(identity_service, "db", stub)
    return stub


async def _save(body: dict[str, Any], *, user_id: str = USER_ID) -> dict[str, Any]:
    payload = DesignerProfileUpdate(**body)
    values = payload.model_dump(exclude_unset=True)
    values = await attach_location(values)
    return profile_payload(await update_profile(user_id, values))


async def test_a_stated_address_with_its_district_round_trips(db: _Db) -> None:
    saved = await _save(
        {
            "displayName": "Latha Nayak",
            "location": {**BAGRU, "state": "Rajasthan", "district": "Jaipur", "pincode": "303007"},
        }
    )

    assert saved["location"] is not None, "the profile came back with no address at all"
    assert saved["location"]["state"] == "Rajasthan"
    assert saved["location"]["district"] == "Jaipur"
    assert saved["location"]["pincode"] == "303007"
    assert saved["locationId"] == saved["location"]["id"], (
        "the id beside the object disagrees with the object, so a client cannot tell which to trust"
    )


async def test_a_profile_write_invents_no_coordinate(db: _Db) -> None:
    saved = await _save({"displayName": "Latha Nayak", "city": "Bhubaneswar", "state": "Odisha"})

    assert db.location.created == [], (
        f"a profile save with no address created {len(db.location.created)} Location row(s): "
        f"{db.location.created}"
    )
    assert saved["locationId"] is None
    assert saved["location"] is None


def test_an_address_with_no_coordinate_is_refused_at_the_boundary() -> None:
    with pytest.raises(ValidationError) as caught:
        DesignerProfileUpdate(location={"state": "Rajasthan", "district": "Jaipur"})

    missing = {error["loc"][-1] for error in caught.value.errors()}
    assert {"latitude", "longitude"} <= missing, caught.value.errors()


async def test_an_absent_location_is_kept_and_an_explicit_null_is_refused(db: _Db) -> None:
    first = await _save({"location": {**BAGRU, "state": "Rajasthan", "district": "Jaipur"}})

    kept = await _save({"empanelmentNo": "DCH/EMP/2024/0117"})
    assert kept["locationId"] == first["locationId"], "a save that named no address moved it"
    assert kept["location"]["district"] == "Jaipur"
    assert len(db.location.created) == 1, "a save that named no address wrote a second Location row"

    with pytest.raises(ValidationError):
        DesignerProfileUpdate(location=None)


@pytest.mark.parametrize("months", [12, 99, -1])
def test_a_month_outside_the_band_is_a_422_naming_the_field(months: int) -> None:
    with pytest.raises(ValidationError) as caught:
        DesignerProfileUpdate(experienceMonths=months)

    (error,) = caught.value.errors()
    assert error["loc"] == ("experienceMonths",), error


def test_the_months_can_be_retracted_on_an_artisan_patch() -> None:
    from app.api.routes.artisans import _CLEARABLE_COLUMNS

    assert "experienceMonths" in _CLEARABLE_COLUMNS
    values = ArtisanUpdate(experienceMonths=None).model_dump(exclude_unset=True)
    assert record_service.clean_data(values, clearable=_CLEARABLE_COLUMNS) == {
        "experienceMonths": None
    }


def test_the_wire_body_still_carries_every_column_the_serializer_reads() -> None:
    assert "experienceMonths" in PROFILE_FIELDS
    assert set(PROFILE_FIELDS) <= set(DesignerProfileUpdate.model_fields)
