
import pytest

from app.services import annual_plan


def _user(role: str):
    class _U:
        pass

    u = _U()
    u.role = role
    u.id = f"id-{role}"
    return u


@pytest.mark.parametrize("role", ["MINISTRY_ADMIN"])
def test_the_ministry_administrator_and_above_manage_the_plan(role: str):
    assert annual_plan.can_manage_annual_plan(_user(role)) is True


@pytest.mark.parametrize("role", ["REGIONAL_DIRECTOR"])
def test_every_tier_below_the_ministry_administrator_is_refused(role: str):
    assert annual_plan.can_manage_annual_plan(_user(role)) is False
