from __future__ import annotations

import asyncio
import inspect
from typing import Any

import pytest

from app.api.routes import sanction_orders as sanction_routes
from app.core.deps import (
    ROLE_RANK,
)
from app.services.sanction_orders import (
    can_record_sanction_orders,
    normalise_sanction_order_no,
)


class Fake:
    def __init__(self, role: str) -> None:
        self.role = role


def test_the_floor_is_assistant_director_and_every_tier_below_it_is_refused() -> None:
    allowed = {"ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"}
    refused = {
        "PROFESSOR",
        "INSPECTOR",
        "DESIGNER",
        "RESEARCHER",
        "FIELD_CONTRIBUTOR",
        "CROWDSOURCE_VOLUNTEER",
    }
    assert allowed | refused == set(ROLE_RANK), (
        "a tier exists that this table has not decided about"
    )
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


def test_only_a_content_admin_deletes_a_sanction_order_and_never_a_linked_one() -> None:
    import inspect

    deletes = [
        route
        for route in sanction_routes.router.routes
        if "DELETE" in (getattr(route, "methods", None) or set())
    ]
    assert [route.path for route in deletes] == ["/sanction-orders/{sanction_id}"]
    source = inspect.getsource(sanction_routes.delete_sanction_order)
    assert "assert_can_delete(officer)" in source
    assert "status.HTTP_409_CONFLICT" in source
    assert '"deletedAt": None' in source


@pytest.mark.parametrize(
    "spelling",
    ["SO/2026/42", "so 2026 42", "So.2026.42"],
)
def test_every_house_style_of_one_number_normalises_to_one_key(spelling: str) -> None:
    assert normalise_sanction_order_no(spelling) == "SO202642"


def test_the_designer_directory_offers_no_admin_account_to_an_officer(monkeypatch) -> None:
    from app.services import design_workshop_viewers, designers as designers_service

    captured: dict[str, Any] = {}

    class FakeUsers:
        @staticmethod
        async def find_many(**kwargs: Any) -> list[Any]:
            captured.update(kwargs)
            return []

    class FakeDb:
        user = FakeUsers()

    async def fake_roster() -> tuple[list[str], bool]:
        return ["designer@example.org"], False

    monkeypatch.setattr(designers_service, "db", FakeDb())
    monkeypatch.setattr(design_workshop_viewers, "active_roster_emails", fake_roster)

    def roles_and_arms(where: dict[str, Any]) -> tuple[set[str], list[Any]]:
        clauses = where["AND"]
        roles = set(clauses[0]["role"]["in"])
        arms = next((clause["OR"] for clause in clauses[1:] if "OR" in clause), [])
        return roles, arms

    asyncio.run(designers_service.workshop_capable_accounts(include_admins=False))
    roles, arms = roles_and_arms(captured["where"])
    assert "ADMIN" not in roles and "MASTER_ADMIN" not in roles, roles
    assert "DESIGNER" in roles, roles
    assert arms == [
        {"AND": [{"role": "DESIGNER"}, {"email": {"in": ["designer@example.org"], "mode": "insensitive"}}]}
    ], "the officer's picker must be the empanelled designer roster and nothing else"

    captured.clear()
    asyncio.run(designers_service.workshop_capable_accounts())
    roles, arms = roles_and_arms(captured["where"])
    assert {"ADMIN", "MASTER_ADMIN"} <= roles, (
        "the default must still admit admins — the two admin-adjacent doors depend on it"
    )
    assert {"role": {"in": designers_service.roster_exempt_workshop_roles()}} in arms, arms
    assert set(designers_service.roster_exempt_workshop_roles()) == (
        set(designers_service.workshop_capable_roles()) - {"DESIGNER"}
    )

    source = inspect.getsource(sanction_routes.list_sanction_designers)
    assert "include_admins=False" in source, source


def test_the_five_standing_refusals_are_never_offered_for_confirmation() -> None:
    import inspect

    from app.services import sanction_import

    source = inspect.getsource(sanction_import._review_one_row).replace("\r\n", "\n")
    assert "designer_standing_verdict(" in source
    assert "return refuse(verdict.refusal.detail)" in source
    whole = inspect.getsource(sanction_import).replace("\r\n", "\n")
    body = whole.split('"""', 2)[2] if whole.count('"""') >= 2 else whole
    for spelled_elsewhere in (
        "has been ended. A sanction order does not restore it",
        "cannot let somebody back in",
        "cannot name the officer recording it",
    ):
        assert spelled_elsewhere not in body, spelled_elsewhere
