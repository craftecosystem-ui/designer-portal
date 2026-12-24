from __future__ import annotations

from typing import Any

from app.api.routes import sanction_orders as sanction_routes
from app.services.sanction_orders import (
    can_record_sanction_orders,
)


class Fake:
    def __init__(self, role: str) -> None:
        self.role = role


def test_the_floor_is_assistant_director_and_every_tier_below_it_is_refused() -> None:
    allowed = {"ASSISTANT_DIRECTOR"}
    refused = {"PROFESSOR"}
    for role in sorted(allowed):
        assert can_record_sanction_orders(Fake(role)) is True, role
    for role in sorted(refused):
        assert can_record_sanction_orders(Fake(role)) is False, role


def test_an_account_with_no_role_at_all_is_refused() -> None:
    assert can_record_sanction_orders(Fake("")) is False
    assert can_record_sanction_orders(None) is False
    assert can_record_sanction_orders({"role": "NOT_A_TIER"}) is False


def _dependency_calls(dependant: Any) -> set[Any]:
    found: set[Any] = set()
    stack = list(getattr(dependant, "dependencies", []))
    while stack:
        node = stack.pop()
        call = getattr(node, "call", None)
        if call is not None:
            found.add(call)
        stack.extend(getattr(node, "dependencies", []))
    return found


def test_every_route_on_the_prefix_carries_the_sanction_gate_read_included() -> None:
    routes = [route for route in sanction_routes.router.routes if hasattr(route, "dependant")]
    assert len(routes) == 14, [getattr(r, "path", None) for r in routes]
    for route in routes:
        calls = _dependency_calls(route.dependant)
        assert sanction_routes.require_sanction_recorder in calls, route.path
