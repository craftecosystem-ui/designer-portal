from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core import deps
from app.schemas import design_workshop_approvals as plans, design_workshop_review_loop as loop
from app.services import design_workshop_posts as posts

BACKEND = Path(__file__).resolve().parents[1]
SCHEMA = BACKEND / "prisma" / "schema.prisma"
AT = datetime(2026, 10, 10, 9, 30, tzinfo=UTC)


def _enum(name: str) -> set[str]:
    text = SCHEMA.read_text(encoding="utf-8")
    block = re.search(rf"^enum {name} \{{(.*?)^\}}", text, re.DOTALL | re.MULTILINE)
    return {
        line.strip()
        for line in block.group(1).splitlines()
        if line.strip() and not line.strip().startswith(("/", "#"))
    }


def test_the_approving_authority_is_the_ministry_admin_and_the_master_admin_and_nobody_else():
    assert frozenset({"MINISTRY_ADMIN", "MASTER_ADMIN"}) == deps.APPROVAL_AUTHORITY_ROLES
    for role in ("REGIONAL_DIRECTOR", "MINISTRY_ADMIN", "MASTER_ADMIN"):
        user = SimpleNamespace(role=role)
        assert deps.can_approve_design_workshops(user) is (role in deps.APPROVAL_AUTHORITY_ROLES)
    assert not deps.can_approve_design_workshops(SimpleNamespace(role="ADMIN"))
    assert not deps.can_approve_design_workshops(None)


def test_rule_seven_bars_authors_and_inspectors_and_nothing_else():
    assert posts.approval_refusals(posts=frozenset(), authored=frozenset()) == []
    by_access = posts.approval_refusals(posts=frozenset(), authored={posts.DESIGNER_ACCESS})
    assert len(by_access) == 1 and "nobody approves their own work" in by_access[0]
    by_writes = posts.approval_refusals(posts=frozenset(), authored={posts.STAGE_WRITES})
    assert "written its stages" in by_writes[0]
    inspecting = posts.approval_refusals(posts={posts.INSPECTOR}, authored=frozenset())
    assert len(inspecting) == 1 and "inspects" in inspecting[0]
    for post in (posts.ASSISTANT_DIRECTOR, posts.REGIONAL_DIRECTOR):
        assert posts.approval_refusals(posts={post}, authored=frozenset()) == []


def test_approved_and_handed_on_are_frozen_and_a_legacy_submitted_is_not():
    assert plans.frozen_refusal("APPROVED", None) == plans.FROZEN_APPROVED
    assert plans.frozen_refusal("SUBMITTED", AT) == plans.FROZEN_HANDED_ON
    assert plans.frozen_refusal("SUBMITTED", None) is None
    for status_value in ("NEEDS_REVISION",):
        assert not plans.is_frozen(status_value, None)


def test_a_round_of_zero_is_refused_by_every_decision():
    for builder in (plans.approve_plans, plans.hand_on_plans):
        with pytest.raises(loop.InspectionRuleViolation):
            builder(workshop_id="dw_1", round=0, actor_id="a", at=AT)
    with pytest.raises(loop.InspectionRuleViolation):
        plans.revise_plans(workshop_id="dw_1", round=0, actor_id="a", at=AT, note="x")


def test_no_plan_may_write_a_review_log_status_record_status_lacks():
    assert _enum("RecordStatus") == loop.RECORD_STATUSES
    with pytest.raises(loop.InspectionRuleViolation):
        loop.InspectionWritePlan(
            table="ReviewLog", operation=loop.Operation.CREATE, data={"status": "SUBMITTED"}
        )


def test_every_approvals_route_stands_behind_the_authority_and_the_literal_comes_first():
    from app.api.routes import design_workshop_approvals as routes

    seen = []
    for route in routes.router.routes:
        names = {dep.call.__name__ for dep in route.dependant.dependencies}
        assert "require_approving_authority" in names, route.path
        seen.append((min(route.methods), route.path))
    assert seen.index(("GET", "/design-workshop-approvals/awaiting-count")) < seen.index(
        ("GET", "/design-workshop-approvals/{workshop_id}")
    )
    assert {p for m, p in seen if m == "POST"} == {
        "/design-workshop-approvals/{workshop_id}/report",
        "/design-workshop-approvals/{workshop_id}/approve",
        "/design-workshop-approvals/{workshop_id}/revise",
        "/design-workshop-approvals/{workshop_id}/hand-on",
        "/design-workshop-approvals/{workshop_id}/approve-and-hand-on",
        "/design-workshop-approvals/{workshop_id}/delivery/resend",
    }
