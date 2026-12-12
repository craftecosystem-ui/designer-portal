from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.services import design_workshops as service

WORKSHOP_ID = "dw-1"
OWNER_ID = "u-owner"


def _workshop(deleted: bool = False) -> Any:
    return SimpleNamespace(
        id=WORKSHOP_ID,
        createdById=OWNER_ID,
        deletedAt=SimpleNamespace() if deleted else None,
    )


def _user(role: str, uid: str = "u-grantee") -> Any:
    return SimpleNamespace(id=uid, role=role)


class _WorkshopTable:
    def __init__(self, row: Any) -> None:
        self.row = row
        self.finds: list[dict[str, Any]] = []

    async def find_unique(self, **kwargs: Any) -> Any:
        self.finds.append(kwargs)
        return self.row


def _install(monkeypatch: Any, *, row: Any, grant: bool) -> list[tuple[str, str]]:
    asked: list[tuple[str, str]] = []

    async def _has_viewer_grant(workshop_id: str, user_id: str) -> bool:
        asked.append((workshop_id, user_id))
        return grant

    monkeypatch.setattr(service, "db", SimpleNamespace(designworkshop=_WorkshopTable(row)))
    monkeypatch.setattr(service, "has_viewer_grant", _has_viewer_grant)
    return asked


@pytest.mark.parametrize("role", ["RESEARCHER", "PROFESSOR", "FIELD_CONTRIBUTOR", "INSPECTOR"])
async def test_a_grant_is_not_honoured_once_the_account_leaves_the_workshop_roles(
    monkeypatch, role
):
    asked = _install(monkeypatch, row=_workshop(), grant=True)
    with pytest.raises(HTTPException) as refusal:
        await service.load_workshop_or_404(WORKSHOP_ID, _user(role))
    assert refusal.value.status_code == 404
    assert refusal.value.detail == "Record not found", (
        "the refusal must be indistinguishable from a stranger's — a different status or a "
        "different sentence confirms to a demoted account that the id exists"
    )
    assert asked == [], (
        "the grant table was queried for an account whose role can never be admitted; the role "
        "test has to come first, or the fix costs a round trip instead of saving one"
    )


async def test_a_designer_without_a_grant_is_still_refused(monkeypatch):
    _install(monkeypatch, row=_workshop(), grant=False)
    with pytest.raises(HTTPException) as refusal:
        await service.load_workshop_or_404(WORKSHOP_ID, _user("DESIGNER"))
    assert refusal.value.status_code == 404


async def test_a_deleted_workshop_still_answers_409_to_a_designer_grantee(monkeypatch):
    _install(monkeypatch, row=_workshop(deleted=True), grant=True)
    with pytest.raises(HTTPException) as conflict:
        await service.load_workshop_or_404(WORKSHOP_ID, _user("DESIGNER"), for_edit=True)
    assert conflict.value.status_code == 409

    _install(monkeypatch, row=_workshop(deleted=True), grant=True)
    with pytest.raises(HTTPException) as refusal:
        await service.load_workshop_or_404(WORKSHOP_ID, _user("RESEARCHER"), for_edit=True)
    assert refusal.value.status_code == 404


async def test_an_inspector_holding_a_viewer_row_still_cannot_come_through_this_door(monkeypatch):
    _install(monkeypatch, row=_workshop(), grant=True)
    with pytest.raises(HTTPException) as refusal:
        await service.load_workshop_or_404(WORKSHOP_ID, _user("INSPECTOR"), for_edit=True)
    assert refusal.value.status_code == 404


def _posts_held(monkeypatch: Any, held: dict[str, frozenset[str]]) -> list[str]:
    from app.services import design_workshop_posts

    asked: list[str] = []

    async def _among(workshop_id: str, user_ids: Any) -> dict[str, frozenset[str]]:
        ids = list(user_ids)
        asked.extend(ids)
        return {uid: held[uid] for uid in ids if uid in held}

    monkeypatch.setattr(design_workshop_posts, "supervisory_posts_among", _among)
    return asked


@pytest.mark.parametrize(
    ("role", "post", "named"),
    [
        ("ADMIN", "INSPECTOR", "inspector"),
        ("MASTER_ADMIN", "ASSISTANT_DIRECTOR", "Assistant Director"),
        ("ADMIN", "REGIONAL_DIRECTOR", "Regional Director"),
    ],
)
async def test_an_admin_holding_a_post_on_the_workshop_cannot_write_it(monkeypatch, role, post, named):
    _install(monkeypatch, row=_workshop(), grant=False)
    _posts_held(monkeypatch, {"u-grantee": frozenset({post})})
    with pytest.raises(HTTPException) as refusal:
        await service.load_workshop_or_404(WORKSHOP_ID, _user(role), for_edit=True)
    assert refusal.value.status_code == 403
    assert f"You are this workshop's {named}" in refusal.value.detail
    assert "does not write it" in refusal.value.detail

    record = await service.load_workshop_or_404(WORKSHOP_ID, _user(role))
    assert record.id == WORKSHOP_ID, "holding a post must not cost the holder their READ"


@pytest.mark.parametrize(("role", "admitted"), [("DESIGNER", True), ("RESEARCHER", False)])
async def test_a_demoted_viewer_can_no_longer_print_join_cards(monkeypatch, role, admitted):
    from app.services import design_workshop_grants as grants

    async def _has_viewer_grant(workshop_id: str, user_id: str) -> bool:
        return True

    monkeypatch.setattr(grants, "db", SimpleNamespace(designworkshop=_WorkshopTable(_workshop())))
    monkeypatch.setattr(grants, "has_viewer_grant", _has_viewer_grant)
    if admitted:
        record = await grants._workshop_for_issuer_or_404(WORKSHOP_ID, _user(role))
        assert record.id == WORKSHOP_ID
        return
    with pytest.raises(HTTPException) as refusal:
        await grants._workshop_for_issuer_or_404(WORKSHOP_ID, _user(role))
    assert (refusal.value.status_code, refusal.value.detail) == (404, "Record not found")
