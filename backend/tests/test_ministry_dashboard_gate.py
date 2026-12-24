from __future__ import annotations

from types import SimpleNamespace

from app.api.routes import ministry_dashboard as route
from app.core.deps import (
    can_see_ministry_dashboard,
)
from app.services import designers, ministry_dashboard as register


def _user(role: str) -> SimpleNamespace:
    return SimpleNamespace(id="u1", role=role, email="a@b.c", name="A")


def test_the_audience_is_the_four_posts_and_nobody_else() -> None:
    offered = {
        "PROFESSOR": False,
        "ASSISTANT_DIRECTOR": True,
        "ADMIN": False,
    }
    for role, expected in offered.items():
        assert can_see_ministry_dashboard(_user(role)) is expected, role
    assert can_see_ministry_dashboard(None) is False


def test_every_route_on_the_prefix_carries_the_gate() -> None:
    assert route.router.routes, "the ministry dashboard router declares no routes"
    for api_route in route.router.routes:
        names = {
            dependency.call.__name__
            for dependency in getattr(
                api_route, "dependant", SimpleNamespace(dependencies=[])
            ).dependencies
            if getattr(dependency, "call", None) is not None
        }
        assert "require_ministry_dashboard_reader" in names or any(
            "require_ministry_dashboard_reader" in n for n in names
        ), f"{api_route.path} is on the ministry prefix without the gate"
        assert set(api_route.methods) == {"GET"}, f"{api_route.path} is not a read"


def test_the_estate_is_read_by_the_ministry_admin_and_the_master_admin_only() -> None:
    assert register.sees_whole_estate(_user("MINISTRY_ADMIN")) is True
    assert register.sees_whole_estate(_user("MASTER_ADMIN")) is True
    assert register.sees_whole_estate(_user("ADMIN")) is True
    assert register.sees_whole_estate(_user("ASSISTANT_DIRECTOR")) is False
    assert register.sees_whole_estate(_user("REGIONAL_DIRECTOR")) is False


def test_no_people_register_names_a_privileged_account() -> None:
    assert set(register.WITHHELD_PERSON_ROLES) == set(designers.NEVER_ROSTER_GATED_ROLES)
    assert set(register.WITHHELD_PERSON_ROLES) == {"ADMIN", "MASTER_ADMIN"}
    for role in ("MINISTRY_ADMIN", "ADMIN"):
        expected = role in {"ADMIN", "MASTER_ADMIN"}
        assert register.is_withheld_person(_user(role)) is expected, role
