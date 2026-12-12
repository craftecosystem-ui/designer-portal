import pytest
from fastapi import HTTPException

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.api.routes.design_workshops import _require_designer
from app.core.deps import (
    assert_can_create_design_workshops,
    can_create_design_workshops,
    can_run_design_workshops,
)


class _User:
    def __init__(self, role: str) -> None:
        self.role = role
        self.id = "u1"


REFUSED = ("CROWDSOURCE_VOLUNTEER", "FIELD_CONTRIBUTOR", "RESEARCHER", "PROFESSOR")
MAY_NOT_CREATE = ("CROWDSOURCE_VOLUNTEER", "FIELD_CONTRIBUTOR", "RESEARCHER", "DESIGNER", "PROFESSOR")


@pytest.mark.parametrize("role", REFUSED)
def test_everyone_else_is_refused_by_the_ROUTE_and_not_only_by_the_menu(role):
    assert can_run_design_workshops(_User(role)) is False
    with pytest.raises(HTTPException) as raised:
        _require_designer(_User(role))
    assert raised.value.status_code == 403


@pytest.mark.parametrize("role", MAY_NOT_CREATE)
def test_nobody_else_may_start_one_and_a_DESIGNER_is_the_point(role):
    assert can_create_design_workshops(_User(role)) is False
    with pytest.raises(HTTPException) as raised:
        assert_can_create_design_workshops(_User(role))
    assert raised.value.status_code == 403
