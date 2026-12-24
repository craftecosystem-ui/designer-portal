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


def test_an_inspector_may_not_rewrite_what_it_may_review() -> None:
    for creator_role in ("DESIGNER",):
        assert deps.can_review_record(_user(INSPECTOR), creator_role) is True, creator_role
        assert deps.can_edit_others_record(_user(INSPECTOR), creator_role) is False, creator_role


@pytest.mark.parametrize(
    "predicate",
    [
        "can_manage_questionnaire",
        "can_download_dataset",
    ],
)
def test_an_inspector_holds_nothing_gated_at_professor_or_admin(predicate: str) -> None:
    assert getattr(deps, predicate)(_user(INSPECTOR)) is False
