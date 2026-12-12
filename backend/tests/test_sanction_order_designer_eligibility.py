from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from app.core.deps import DESIGN_WORKSHOP_ROLES, ROLE_RANK
from app.services import sanction_orders
from app.services.designers import canonical_email, normalise_email
from app.services.sanction_orders import (
    SANCTION_ADMISSION_NOTE,
    _an_admission_that_preserves_an_admins_decision,
    _refuse_if_the_named_account_cannot_run_the_workshop,
    _refuse_if_the_officer_named_themselves,
)

NOTE = SANCTION_ADMISSION_NOTE.format(no="SO/2026/42", officer="An Officer")
OTHER_NOTE = SANCTION_ADMISSION_NOTE.format(no="SO/2027/7", officer="An Officer")


class Account:
    def __init__(self, role: str, *, name: str = "Named Person", email: str = "d@example.org"):
        self.role = role
        self.name = name
        self.email = email


class Row:
    def __init__(
        self,
        *,
        admitRole: str | None = None,
        fullName: str | None = None,
        notes: str | None = None,
        decidedById: str | None = None,
        decidedAt: Any = None,
    ) -> None:
        self.admitRole = admitRole
        self.fullName = fullName
        self.notes = notes
        self.decidedById = decidedById
        self.decidedAt = decidedAt


def _refused(user: Any) -> bool:
    try:
        _refuse_if_the_named_account_cannot_run_the_workshop(user)
    except HTTPException as exc:
        assert exc.status_code == 422
        return True
    return False


def test_the_refusal_agrees_with_the_predicate_that_actually_decides_access():
    for role in ROLE_RANK:
        will_be_lifted = ROLE_RANK[role] < ROLE_RANK["DESIGNER"]
        may_run = role in DESIGN_WORKSHOP_ROLES
        assert _refused(Account(role)) is (not will_be_lifted and not may_run), (
            f"{role} (rank {ROLE_RANK[role]}) is decided differently by the sanction flow's phase-0 "
            f"refusal than by DESIGN_WORKSHOP_ROLES, which is the set load_workshop_or_404 reads"
        )


def _keys(address: str) -> list[str]:
    literal = normalise_email(address)
    canonical = canonical_email(literal)
    return [literal] if canonical == literal else [literal, canonical]


def _self_named(officer_email: str | None, designer_email: str) -> bool:
    try:
        _refuse_if_the_officer_named_themselves(
            Account("ASSISTANT_DIRECTOR", email=officer_email), _keys(designer_email)
        )
    except HTTPException as exc:
        assert exc.status_code == 422
        return True
    return False


def test_an_officer_may_not_name_their_own_address():
    assert _self_named("officer@example.org", "officer@example.org") is True


def test_an_officer_may_not_name_an_alias_of_their_own_mailbox():
    assert _self_named("a.k.officer@gmail.com", "akofficer+design@gmail.com") is True
    assert _self_named("akofficer@gmail.com", "a.k.officer@gmail.com") is True


@pytest.mark.parametrize("stored", ["ADMIN", "MASTER_ADMIN", "MINISTRY_ADMIN"])
def test_a_tier_above_designer_is_never_lowered(stored: str) -> None:
    assert (
        _an_admission_that_preserves_an_admins_decision(
            Row(admitRole=stored), designer_name="Sandhya", note=NOTE
        )["admit_role"]
        is None
    )


def test_a_second_sanction_order_for_the_same_designer_appends_rather_than_replaces():
    assert (
        _an_admission_that_preserves_an_admins_decision(
            Row(notes=NOTE), designer_name="Sandhya", note=OTHER_NOTE
        )["note"]
        == f"{NOTE} {OTHER_NOTE}"
    )


@pytest.mark.parametrize("spelling", ["new.master@gmail.com", "newmaster+old.order@gmail.com"])
async def test_no_link_is_reissued_for_an_account_on_the_master_admins_mailbox(
    monkeypatch, spelling
):
    from types import SimpleNamespace

    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "master_admin_email", "new.master@gmail.com")
    planted = SimpleNamespace(
        id="acct-planted",
        email=spelling,
        name="Planted By An Old Order",
        role="DESIGNER",
        authProvider="LOCAL",
        passwordHash="a-hash-the-register-minted",
    )

    class _Users:
        async def find_unique(self, where):
            return planted if where == {"id": planted.id} else None

    async def _never(**_kwargs):
        raise AssertionError("a link was minted for the master admin's mailbox")

    monkeypatch.setattr(sanction_orders, "db", SimpleNamespace(user=_Users()))
    monkeypatch.setattr(sanction_orders.credential_links, "issue_link", _never)
    row = SimpleNamespace(accountCreated=True, designerUserId=planted.id)
    officer = SimpleNamespace(
        id="acct-officer", role="ASSISTANT_DIRECTOR", email="officer@ministry.gov.in"
    )
    with pytest.raises(HTTPException) as refused:
        await sanction_orders.reissue_credential_link(row, officer)
    assert refused.value.status_code == 422
    assert refused.value.detail == sanction_orders.SANCTION_MASTER_MAILBOX
