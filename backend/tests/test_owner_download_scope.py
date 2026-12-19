import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services import access


def _user(role: str, flag: bool = False, user_id: str = "u-1") -> SimpleNamespace:
    return SimpleNamespace(id=user_id, role=role, canDownloadDataset=flag)


def _grant(all_data: bool, items: list[tuple[str, str]], tier: str = "DOWNLOAD") -> SimpleNamespace:
    return SimpleNamespace(
        status="GRANTED",
        tier=tier,
        allData=all_data,
        scopeItems=[SimpleNamespace(recordType=t, recordId=i) for t, i in items],
    )


def _scope(monkeypatch, user: SimpleNamespace, grant: SimpleNamespace | None):
    async def _active(_grantee: str, _owner: str) -> SimpleNamespace | None:
        return grant

    monkeypatch.setattr(access, "active_grant", _active)
    return asyncio.run(access.owner_download_scope(user, "owner-9"))


def test_a_flagged_researcher_without_a_grant_is_refused(monkeypatch):
    with pytest.raises(HTTPException) as refused:
        _scope(monkeypatch, _user("RESEARCHER", flag=True), None)
    assert refused.value.status_code == 403


def test_a_professor_sees_every_researchers_data(monkeypatch):
    assert _scope(monkeypatch, _user("PROFESSOR"), None) is None


def test_an_owner_sees_their_own_data(monkeypatch):
    assert asyncio.run(access.owner_download_scope(_user("RESEARCHER", user_id="owner-9"), "owner-9")) is None


def test_a_flagged_researcher_with_a_scoped_grant_gets_only_the_named_records(monkeypatch):
    scope = _scope(
        monkeypatch,
        _user("RESEARCHER", flag=True),
        _grant(False, [("Artisan", "a-1"), ("Artisan", "a-2")]),
    )
    assert scope == {"artisan": {"a-1", "a-2"}}
