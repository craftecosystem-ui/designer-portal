
import pytest

from app.core import deps
from app.services import annual_plan

FLOOR = 48


def _user(role: str):
    class _U:
        pass

    u = _U()
    u.role = role
    u.id = f"id-{role}"
    return u


@pytest.mark.parametrize("role", ["MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"])
def test_the_ministry_administrator_and_above_manage_the_plan(role: str):
    assert annual_plan.can_manage_annual_plan(_user(role)) is True


@pytest.mark.parametrize(
    "role", sorted(r for r, rank in deps.ROLE_RANK.items() if rank < FLOOR)
)
def test_every_tier_below_the_ministry_administrator_is_refused(role: str):
    assert annual_plan.can_manage_annual_plan(_user(role)) is False


def test_a_user_with_no_role_at_all_is_refused():
    assert annual_plan.can_manage_annual_plan(None) is False
    assert annual_plan.can_manage_annual_plan(_user("NOT_A_ROLE")) is False
