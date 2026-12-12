from __future__ import annotations

import ast
import inspect
import textwrap
from pathlib import Path
from types import SimpleNamespace

from app.api.routes import ministry_dashboard as route
from app.core.deps import (
    ROLE_RANK,
    can_see_ministry_dashboard,
)
from app.services import designers, ministry_dashboard as register

REPO = Path(__file__).resolve().parents[2]
def _user(role: str) -> SimpleNamespace:
    return SimpleNamespace(id="u1", role=role, email="a@b.c", name="A")


def test_the_audience_is_the_four_posts_and_nobody_else() -> None:
    offered = {
        "CROWDSOURCE_VOLUNTEER": False,
        "FIELD_CONTRIBUTOR": False,
        "RESEARCHER": False,
        "DESIGNER": False,
        "INSPECTOR": False,
        "PROFESSOR": False,
        "ASSISTANT_DIRECTOR": True,
        "REGIONAL_DIRECTOR": True,
        "MINISTRY_ADMIN": True,
        "ADMIN": False,
        "MASTER_ADMIN": True,
    }
    assert set(offered) == set(ROLE_RANK), "a tier was added to the ladder and not to this table"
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


def test_the_register_export_reads_no_stage_content() -> None:
    import inspect

    source = inspect.getsource(route.export_design_workshops_csv)
    for reader in (
        "entry_rows",
        "_stages_payload",
        "dwstageentry",
        "load_transcript",
        "transcripts",
        "workshop_data",
        "assemble_workshop_data",
    ):
        assert reader not in source, (
            f"the ministry register export reaches stage content through `{reader}` — taking stage "
            "data out of the product is DESIGN_WORKSHOP_DATA_EXPORT_ROLES, which refuses every tier "
            "this route admits. Get the export role and a decision record, not a new read."
        )

    assert "workshop_summary(record)" in source
    assert "progress.get(workshop_id)" in source
    assert "beneficiaries.get(workshop_id" in source


def test_the_beneficiary_export_is_the_shared_one_and_masks_by_construction() -> None:
    from app.api.routes import export
    from app.core.deps import can_download_dataset
    from app.services.record_fields import ARTISAN

    paths = {r.path for r in export.router.routes}
    assert "/export/artisans.csv" in paths, "the beneficiary export is gone"

    for role in ("ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "MASTER_ADMIN"):
        assert can_download_dataset(_user(role)) is True, role

    identity_labels = {
        field.label
        for field in ARTISAN.fields
        if "aadhaar" in field.label.lower() or "pehchan" in field.label.lower()
    }
    assert identity_labels, "the artisan registry no longer declares the regulated identity columns"
    source = (REPO / "backend/app/services/record_fields.py").read_text(encoding="utf-8")
    assert '_f("Aadhaar number", aadhaar_fingerprint.stored_mask)' in source
    assert "mask_aadhaar(a.pehchanCardNumber)" in source


_PEOPLE_PATHS = (
    "/ministry-dashboard/designers",
    "/ministry-dashboard/officers",
    "/ministry-dashboard/inspectors",
)

def _function_body(function: object) -> ast.AST:
    tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
    node = tree.body[0]
    body = list(getattr(node, "body", []))
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    return ast.Module(body=body, type_ignores=[])


def _code_of(function: object) -> str:
    return ast.unparse(_function_body(function))


def _keys_written_to(function: object, name: str) -> set[str]:
    written: set[str] = set()
    for node in ast.walk(_function_body(function)):
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.ctx, ast.Store)
            and isinstance(node.value, ast.Name)
            and node.value.id == name
        ):
            for inner in ast.walk(node.slice):
                if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                    written.add(inner.value)
    return written


def test_the_people_registers_are_reads_behind_the_gate_with_no_id_segment() -> None:
    for api_route in route.router.routes:
        if api_route.path not in _PEOPLE_PATHS:
            continue
        assert set(api_route.methods) == {"GET"}, f"{api_route.path} is not a read"
        assert "{" not in api_route.path, f"{api_route.path} is parameterised"
        names = {
            dependency.call.__name__
            for dependency in api_route.dependant.dependencies
            if getattr(dependency, "call", None) is not None
        }
        assert "require_ministry_dashboard_reader" in names, (
            f"{api_route.path} is on the ministry prefix without the gate"
        )


def test_the_people_registers_widen_no_gate_and_grow_no_rank_floor() -> None:
    for function in (route.list_designers, route.list_officers, route.list_inspectors):
        code = _code_of(function)
        for gate in (
            "can_manage_designer_roster",
            "require_workshop_assigner",
            "require_admin",
            "has_rank",
            "designerroster",
        ):
            assert gate not in code, (
                f"{function.__name__} reaches {gate!r}. The answer to a tier needing a list is a "
                "fifth door with a narrower payload, never a widened gate — see "
                "routes/sanction_orders.list_sanction_designers."
            )


def test_the_people_registers_compose_the_scope_under_and_and_never_beside_the_search() -> None:
    for function in (route.list_designers, route.list_officers, route.list_inspectors):
        code = _code_of(function)
        assert "_design_where(" in code, (
            f"{function.__name__} builds its own where clause instead of using the composer that "
            "puts the scope on AND"
        )
        assert "'OR'" not in code and '"OR"' not in code, (
            f"{function.__name__} names where['OR'] — the search box owns that key"
        )


def test_the_envelope_keys_are_pinned_so_a_people_list_cannot_lose_its_disclosures() -> None:
    assert _keys_written_to(route._people_envelope, "payload") == {
        "scope",
        "scopeLabel",
        "standingVocabulary",
        "standingGroups",
        "scan",
        "progressScoreCap",
        "progressRead",
        "progressNote",
        "withheldAccounts",
        "withheldAccountsNote",
        "includesUnpostedAccounts",
        "unpostedAccountsNote",
    }


def test_no_people_register_names_a_privileged_account() -> None:
    assert set(register.WITHHELD_PERSON_ROLES) == set(designers.NEVER_ROSTER_GATED_ROLES)
    assert set(register.WITHHELD_PERSON_ROLES) == {"ADMIN", "MASTER_ADMIN"}
    for role in ROLE_RANK:
        expected = role in {"ADMIN", "MASTER_ADMIN"}
        assert register.is_withheld_person(_user(role)) is expected, role


def test_the_withheld_accounts_are_counted_and_the_count_is_on_the_wire() -> None:
    for function in (route.list_designers, route.list_officers, route.list_inspectors):
        code = _code_of(function)
        assert "is_withheld_person" in code, f"{function.__name__} does not apply the boundary"
        assert "withheld=len(withheld)" in code, (
            f"{function.__name__} withholds accounts without reporting how many"
        )
