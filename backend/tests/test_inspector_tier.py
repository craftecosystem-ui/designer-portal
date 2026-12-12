from types import SimpleNamespace

import pytest

from app.core import deps

INSPECTOR = "INSPECTOR"


def _user(role: str, user_id: str = "u1") -> SimpleNamespace:
    return SimpleNamespace(
        id=user_id,
        email=f"{user_id}@example.test",
        name="Test",
        role=role,
        canReview=False,
        canManageQuestionnaire=False,
        canManageCrafts=False,
        canManageWorkshops=False,
        canDownloadDataset=False,
        canViewProvenance=False,
    )


def test_an_inspector_may_not_review_a_peer_or_anyone_above() -> None:
    assert deps.can_review_record(_user(INSPECTOR), INSPECTOR) is False
    assert deps.can_review_record(_user(INSPECTOR), "PROFESSOR") is False
    assert deps.can_review_record(_user(INSPECTOR), "ADMIN") is False
    assert deps.can_review_record(_user(INSPECTOR), "MASTER_ADMIN") is False


def test_an_inspector_may_not_rewrite_what_it_may_review() -> None:
    for creator_role in ("DESIGNER", "RESEARCHER", "FIELD_CONTRIBUTOR", "CROWDSOURCE_VOLUNTEER"):
        assert deps.can_review_record(_user(INSPECTOR), creator_role) is True, creator_role
        assert deps.can_edit_others_record(_user(INSPECTOR), creator_role) is False, creator_role


def test_an_inspector_has_no_design_workshop_authority() -> None:
    assert INSPECTOR not in deps.DESIGN_WORKSHOP_ROLES
    assert deps.can_run_design_workshops(_user(INSPECTOR)) is False
    assert deps.can_create_design_workshops(_user(INSPECTOR)) is False
    assert INSPECTOR not in deps.DESIGN_WORKSHOP_CREATOR_ROLES


@pytest.mark.parametrize(
    "predicate",
    [
        "can_manage_questionnaire",
        "can_manage_crafts",
        "can_manage_workshops",
        "can_download_dataset",
        "can_manage_designer_roster",
        "can_manage_access_roster",
    ],
)
def test_an_inspector_holds_nothing_gated_at_professor_or_admin(predicate: str) -> None:
    assert getattr(deps, predicate)(_user(INSPECTOR)) is False


def test_an_inspector_is_not_an_admin() -> None:
    assert deps.is_admin(_user(INSPECTOR)) is False
    assert deps.is_master_admin(_user(INSPECTOR)) is False
    assert deps.has_rank(_user(INSPECTOR), "PROFESSOR") is False
    assert deps.has_rank(_user(INSPECTOR), "DESIGNER") is True
