import asyncio
from typing import Any

import pytest
from fastapi import HTTPException

from app.services.record_filters import (
    build_record_wheres,
    enum_filter_list_or_422,
)


class FakeUser:
    def __init__(self, role: str = "CROWDSOURCE", user_id: str = "u1"):
        self.role = role
        self.id = user_id


ADMIN = FakeUser(role="ADMIN", user_id="admin")
VOLUNTEER = FakeUser()


def test_the_download_predicate_still_narrows_below_professor(monkeypatch):
    from app.services import records

    calls: list[str] = []
    WORKSHOP_ARM = {"linkedRecordType": "designWorkshop", "linkedRecordId": {"in": ["dw-1"]}}

    async def _fake_branches(user_id: str) -> list[dict[str, Any]]:
        calls.append(user_id)
        return [WORKSHOP_ARM]

    monkeypatch.setattr(records, "_design_workshop_media_branches", _fake_branches)

    async def _no_scoped_grants(user_id: str) -> tuple[set[str], dict[str, frozenset[str]]]:
        return set(), {}

    monkeypatch.setattr(records, "granted_scopes", _no_scoped_grants)

    record_where = asyncio.run(records.owned_or_granted_where(VOLUNTEER))
    assert record_where["OR"][0] == {"createdById": "u1"}
    assert record_where["OR"][1]["createdBy"]["is"]["dataAccessAsOwner"]["some"] == {
        "granteeId": "u1",
        "status": "GRANTED",
        "allData": True,
    }
    assert len(record_where["OR"]) == 2
    assert calls == [], "the record variant paid for a workshop lookup it has no use for"

    media = asyncio.run(records.owned_or_granted_where(VOLUNTEER, owner_field="uploadedById"))
    assert media["OR"][0] == {"uploadedById": "u1"}
    assert "uploadedBy" in media["OR"][1]
    assert media["OR"][2] == WORKSHOP_ARM, "the co-designer's recordings arm is gone"
    assert calls == ["u1"]

    assert asyncio.run(records.owned_or_granted_where(ADMIN)) == {}
    assert asyncio.run(records.owned_or_granted_where(ADMIN, owner_field="uploadedById")) == {}
    assert calls == ["u1"]


def test_mine_means_mine_at_every_rank():
    from app.services.records import own_rows_where

    assert asyncio.run(own_rows_where(VOLUNTEER)) == {"createdById": "u1"}
    assert asyncio.run(own_rows_where(ADMIN)) == {"createdById": "admin"}
    assert asyncio.run(own_rows_where(ADMIN, owner_field="uploadedById")) == {"uploadedById": "admin"}


def test_an_unknown_status_is_a_422_that_names_the_values_rather_than_a_500():
    from app.services.records import RECORD_STATUSES, enum_filter_or_422

    assert enum_filter_or_422("APPROVED", RECORD_STATUSES) == "APPROVED"
    for bad in ("draft", ""):
        with pytest.raises(HTTPException) as raised:
            enum_filter_or_422(bad, RECORD_STATUSES)
        assert raised.value.status_code == 422
        assert "APPROVED" in raised.value.detail
        assert "status must be one of" in raised.value.detail


MIXED_VOCABULARY = frozenset({"ADMIN", "DESIGNER", "MASTER_ADMIN", "default"})


def test_an_unknown_token_is_a_422_that_names_the_valid_values():
    with pytest.raises(HTTPException) as raised:
        enum_filter_list_or_422(["ADMIN", "DESIGNR"], MIXED_VOCABULARY, field="roles")
    assert raised.value.status_code == 422
    assert "DESIGNR" in raised.value.detail
    assert "roles must be one of" in raised.value.detail
    for member in MIXED_VOCABULARY:
        assert member in raised.value.detail, member

    assert "Unknown roles value: DESIGNR." in raised.value.detail

    with pytest.raises(HTTPException) as raised:
        enum_filter_list_or_422(["ZZZ,AAA"], MIXED_VOCABULARY, field="roles")
    assert "Unknown roles values: AAA, ZZZ." in raised.value.detail


def test_a_nul_byte_never_reaches_an_equality_filter():
    from app.services.records import plain

    assert plain("\x00") == ""
    assert plain("Odi\x00sha") == "Odisha"
    assert plain("\x01\x02Bargarh\x1f") == "Bargarh"
    assert plain("a\tb\nc\rd") == "a\tb\nc\rd"
    assert plain("ସମ୍ବଲପୁରୀ") == "ସମ୍ବଲପୁରୀ", "a stripper that ate real text would be worse"


def test_a_wildcard_typed_into_a_search_box_is_matched_rather_than_honoured():
    from app.services.records import contains

    assert contains("_")["contains"] == r"\_"
    assert contains("%")["contains"] == r"\%"
    assert contains("_designer")["contains"] == r"\_designer"
    assert contains("first_last@org")["contains"] == r"first\_last@org"
    assert contains("100%")["contains"] == r"100\%"

    assert contains("bagru")["contains"] == "bagru"
    assert contains("Ramesh Kumar")["contains"] == "Ramesh Kumar"


def test_the_search_route_carries_the_escape_all_the_way_into_the_where():
    wheres = asyncio.run(build_record_wheres(ADMIN, q="first_last@org"))
    assert wheres["artisans"]["OR"][0]["name"]["contains"] == r"first\_last@org"
