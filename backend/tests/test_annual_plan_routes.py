from app.api.routes import annual_plan as routes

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
