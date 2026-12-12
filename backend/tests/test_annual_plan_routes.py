import inspect

from app.api.routes import annual_plan as routes
from app.services import annual_plan as service

READER_ARMS = {
    ("/annual-plan/years", "GET"),
    ("/annual-plan", "GET"),
    ("/annual-plan/{entry_id}", "GET"),
    ("/annual-plan/{entry_id}", "PATCH"),
}


def test_every_route_on_this_router_carries_the_annual_plan_gate():
    assert len(routes.router.routes) == 13
    for route in routes.router.routes:
        names = [d.call.__name__ for d in route.dependant.dependencies if d.call is not None]
        for method in route.methods:
            wanted = (
                "require_annual_plan_reader"
                if (route.path, method) in READER_ARMS
                else "require_annual_plan_manager"
            )
            assert wanted in names, f"{route.path} {method}: {names}"


def test_every_reader_arm_narrows_to_the_callers_scope():
    for name in ("list_plan_years", "list_annual_plan"):
        assert "plan_scope(" in inspect.getsource(getattr(routes, name)), name
    for name in ("get_annual_plan_entry", "update_annual_plan_entry"):
        assert "_entry_in_scope_or_404(" in inspect.getsource(getattr(routes, name)), name


def test_the_upload_refuses_to_withdraw_from_a_sheet_that_declares_itself_filtered():
    source = inspect.getsource(routes.upload_annual_plan)
    assert "parsed.filterNote" in source
    assert "withdraw_absent and parsed.filterNote" in source
    assert source.index("parsed.filterNote") < source.index("return await apply_parsed_plan(")
    assert "filter_note=_filter_note(" in inspect.getsource(routes.export_annual_plan)


def test_the_upload_never_writes_to_the_design_workshop_table():
    source = inspect.getsource(service.apply_parsed_plan)
    for client in ("db", "tx"):
        assert f"{client}.designworkshop." not in source, f"{client}. reaches the workshop table"
    assert "designWorkshopId" in source, (
        "it may READ the promotion pointer — that is how `absentPromoted` is decided, and how a "
        "promoted row is kept out of the withdraw statement"
    )
