import ast
import asyncio
import inspect
import textwrap
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.routes import design_workshop_oversight as routes
from app.core import deps
from app.schemas import design_workshop_review_loop as review_loop
from app.services import design_workshop_oversight as oversight

ALL_ROLES = tuple(deps.ROLE_RANK)

OFFICERS = {"ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "MINISTRY_ADMIN"}
ASSIGNERS = {"MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"}

SERVING_ADMINS = {"MINISTRY_ADMIN", "ADMIN", "MASTER_ADMIN"}

HOLDERS = {"ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR"} | SERVING_ADMINS

INSPECTABLE = {"INSPECTOR"}


def user(role: str, **extra):
    return SimpleNamespace(
        id=f"u-{role}", name=role.title(), email=f"{role}@x.test", role=role, **extra
    )


@pytest.mark.parametrize("role", ALL_ROLES)
def test_exactly_the_three_ministry_posts_are_officers(role):
    assert oversight.is_officer(user(role)) is (role in OFFICERS), role


@pytest.mark.parametrize("role", ALL_ROLES)
def test_exactly_the_roles_that_may_hold_a_slot_reach_the_officer_surface(role):
    assert oversight.may_hold_oversight(user(role)) is (role in HOLDERS), role
    assert frozenset(HOLDERS) == oversight.OVERSIGHT_HOLDER_ROLES


@pytest.mark.parametrize("role", ALL_ROLES)
def test_exactly_a_ministry_admin_and_the_two_platform_tiers_may_assign(role):
    assert oversight.can_assign_workshop_oversight(user(role)) is (role in ASSIGNERS), role


def test_neither_predicate_admits_a_missing_user():
    assert oversight.is_officer(None) is False
    assert oversight.can_assign_workshop_oversight(None) is False
    assert oversight.is_officer(SimpleNamespace(role=None)) is False


def test_a_designer_is_refused_the_officers_own_surface_and_an_admin_is_not():
    with pytest.raises(HTTPException) as exc:
        oversight.assert_oversight_surface(user("DESIGNER"))
    assert exc.value.status_code == 403
    assert "This page is for Assistant Directors and Regional Directors" in exc.value.detail
    assert "ask an administrator" in exc.value.detail
    for role in ("ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", *sorted(SERVING_ADMINS)):
        oversight.assert_oversight_surface(user(role))


class _Rows:
    def __init__(self, rows=None):
        self.rows = list(rows or [])

    @staticmethod
    def _matches(row, where):
        return all(getattr(row, key, None) == value for key, value in where.items())

    async def find_first(self, where, include=None):
        return next((r for r in self.rows if self._matches(r, where)), None)

    async def find_unique(self, where, include=None):
        return await self.find_first(where)


class _Client:
    def __init__(self, **tables):
        for name, table in tables.items():
            setattr(self, name, table)


WORKSHOP_ID = "cmoversightgate0000000w"
OFFICER_ID = "cmoversightgate0000000o"
STRANGER_ID = "cmoversightgate0000000s"


@pytest.fixture
def scoped(monkeypatch: pytest.MonkeyPatch):
    client = _Client(
        designworkshopoversight=_Rows(
            [SimpleNamespace(designWorkshopId=WORKSHOP_ID, userId=OFFICER_ID)]
        ),
        designworkshop=_Rows([SimpleNamespace(id=WORKSHOP_ID, deletedAt=None)]),
    )
    monkeypatch.setattr(oversight, "db", client)
    return client


def test_an_officer_with_no_oversight_row_sees_nothing_at_all(scoped):
    assert asyncio.run(oversight.has_oversight_scope(WORKSHOP_ID, OFFICER_ID)) is True
    assert asyncio.run(oversight.has_oversight_scope(WORKSHOP_ID, STRANGER_ID)) is False
    assert asyncio.run(oversight.has_oversight_scope("", OFFICER_ID)) is False
    assert asyncio.run(oversight.has_oversight_scope(WORKSHOP_ID, "")) is False


def test_the_loader_re_checks_the_role_even_behind_its_own_dependency(scoped):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            oversight.load_overseen_workshop_or_404(
                WORKSHOP_ID, SimpleNamespace(id=OFFICER_ID, role="DESIGNER")
            )
        )
    assert exc.value.status_code == 404, "404 and not 403 — see the loader's docstring"
    assert exc.value.detail == "Record not found"


def test_a_workshop_out_of_scope_is_a_404_that_reads_like_any_other(scoped):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            oversight.load_overseen_workshop_or_404(
                WORKSHOP_ID, SimpleNamespace(id=STRANGER_ID, role="REGIONAL_DIRECTOR")
            )
        )
    assert (exc.value.status_code, exc.value.detail) == (404, "Record not found")


def test_a_soft_deleted_workshop_is_a_404_with_no_409_arm(scoped):
    scoped.designworkshop.rows = [SimpleNamespace(id=WORKSHOP_ID, deletedAt=object())]
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            oversight.load_overseen_workshop_or_404(
                WORKSHOP_ID, SimpleNamespace(id=OFFICER_ID, role="ASSISTANT_DIRECTOR")
            )
        )
    assert exc.value.status_code == 404


def _dependency_names(route) -> set[str]:
    seen: set[str] = set()
    stack = [route.dependant]
    while stack:
        node = stack.pop()
        if node.call is not None:
            seen.add(getattr(node.call, "__name__", ""))
        stack.extend(node.dependencies)
    return seen


def test_every_route_on_this_prefix_stands_behind_one_of_the_two_doors():
    for route in routes.router.routes:
        gates = _dependency_names(route)
        assert gates & {"require_officer", "require_workshop_assigner"}, (
            f"{route.path} is on the oversight router with neither door"
        )


OFFICER_NOTE_DOORS = {
    "/design-workshop-oversight/assigned/{workshop_id}/feedback",
    "/design-workshop-oversight/assigned/{workshop_id}/feedback/batch",
}


def test_every_route_an_officer_can_reach_is_a_get():
    for route in routes.router.routes:
        if "require_officer" in _dependency_names(route):
            if route.path in OFFICER_NOTE_DOORS:
                assert set(route.methods) == {"POST"}, route.path
                continue
            assert set(route.methods) == {"GET"}, (
                f"{route.methods} {route.path} is reachable by an officer and is not a GET. Read "
                f"the header of app/services/design_workshop_oversight.py before changing this "
                f"test: read-only here is structural, not a policy note."
            )


class _Upload:
    def __init__(self, filename: str | None, payload: bytes = b"") -> None:
        self.filename = filename
        self._payload = payload
        self._at = 0

    async def read(self, size: int = -1) -> bytes:
        if size < 0:
            chunk, self._at = self._payload[self._at :], len(self._payload)
            return chunk
        chunk = self._payload[self._at : self._at + size]
        self._at += size
        return chunk


def test_an_oversized_artisan_upload_is_refused_at_four_megabytes_not_eight():
    from app.api.routes.questionnaire_forms import MAX_UPLOAD_BYTES

    assert routes.MAX_ARTISAN_UPLOAD_BYTES == 4 * 1024 * 1024
    assert MAX_UPLOAD_BYTES == 8 * 1024 * 1024
    assert routes.MAX_ARTISAN_UPLOAD_BYTES < MAX_UPLOAD_BYTES

    oversized = b"PK\x03\x04" + b"x" * routes.MAX_ARTISAN_UPLOAD_BYTES
    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes._read_artisan_upload(_Upload("roster.xlsx", oversized)))
    assert exc.value.status_code == 413
    assert "4 MB" in exc.value.detail
    assert "artisan list" in exc.value.detail


def _body_without_docstring(func) -> str:
    tree = ast.parse(textwrap.dedent(inspect.getsource(func)))
    definition = tree.body[0]
    body = definition.body
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    return chr(10).join(ast.unparse(node) for node in body)


@pytest.mark.parametrize(
    "closed",
    ["PRE_SUBMISSION", "NEEDS_REVISION", "APPROVED", "SUBMITTED", "ARCHIVED"],
)
def test_a_workshop_whose_report_has_been_filed_refuses_a_designer_reassignment(closed):
    workshop = SimpleNamespace(id="w1", status=closed, createdById="c1")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(oversight.reassign_designer(workshop, "d1", actor=user("MINISTRY_ADMIN")))
    assert exc.value.status_code == 422
    spoken = review_loop._LABELS[closed]
    assert spoken in exc.value.detail, exc.value.detail
    assert "_" not in exc.value.detail.split(",")[0], (
        f"the refusal shows a column name rather than a sentence: {exc.value.detail!r}"
    )
    assert "designer" in exc.value.detail


def test_setting_both_capacities_at_once_is_one_transaction():
    source = _body_without_docstring(oversight.apply_oversight)
    assert "db.tx()" in source, (
        "apply_oversight writes both capacities one statement at a time with no transaction; "
        "a fault on the second leaves the first committed under a 500"
    )
    for write in ("delete_many", "upsert"):
        assert f"tx.designworkshopoversight.{write}" in source, (
            f"{write} is issued against the module singleton inside the transaction, so it commits "
            "on its own and a rollback leaves it behind — the exact failure the tx was opened for"
        )
    assert "db.designworkshopoversight.delete_many" not in source
    assert "db.designworkshopoversight.upsert" not in source


def test_the_whole_team_write_never_replaces_the_viewer_set_wholesale():
    source = _body_without_docstring(oversight.set_named_designers)
    assert "replace_viewers" not in source, (
        "the oversight feature replaces the viewer set wholesale; read attach_the_named_designers' "
        "docstring before allowing it"
    )
    assert "attach_the_named_designer(" in source
    assert "remove_one_viewer(" in source
    assert source.index("attach_the_named_designer(") < source.index("remove_one_viewer("), (
        "removals are issued before the adds, so a fault in the gap leaves the workshop with the "
        "outgoing designer gone and the incoming one not yet granted — a state only an ADMIN the "
        "assigner cannot escalate to could repair"
    )


def test_eligibility_is_asked_of_the_added_ids_and_never_of_the_removed_ones():
    source = _body_without_docstring(oversight.set_named_designers)
    assert "assert_every_designer_may_be_named(set(added)," in source
    assert source.index("assert_every_designer_may_be_named(") < source.index(
        "attach_the_named_designer("
    ), "validation runs after the first write, so one bad id leaves the good half applied"


def _viewer(user_id: str, name: str) -> dict[str, str]:
    return {"userId": user_id, "name": name, "email": f"{user_id}@x.test", "role": "DESIGNER"}


@pytest.fixture
def team(monkeypatch: pytest.MonkeyPatch):
    from app.services import designers as designer_service

    calls: dict[str, list] = {
        "added": [],
        "removed": [],
        "lead_moved": [],
        "validated": [],
        "name_cleared": [],
    }
    rows = [_viewer("lead-1", "A. Sharma"), _viewer("co-1", "B. Mohanty")]

    async def _viewer_rows(workshop_id):
        return list(rows)

    async def _prefill(user_id):
        return {"designerName": {"lead-1": "A. Sharma", "co-1": "B. Mohanty"}.get(user_id, "")}

    async def _attach(workshop_id, user_id, *, granted_by_id, creator_id):
        calls["added"].append(user_id)

    async def _remove(workshop_id, user_id):
        calls["removed"].append(user_id)

    async def _validate(user_ids, *, workshop_id=None, appointing=None):
        calls["validated"].append(set(user_ids))
        calls.setdefault("validated_context", []).append((workshop_id, appointing))

    async def _move_lead(workshop_id, user_id, *, actor):
        calls["lead_moved"].append(user_id)
        return ["WORKSHOP_SETUP"]

    async def _clear_name(workshop_id, *, actor):
        calls["name_cleared"].append(workshop_id)
        return ["WORKSHOP_SETUP"]

    async def _named(workshop):
        return []

    monkeypatch.setattr(oversight.design_workshop_viewers, "viewer_rows", _viewer_rows)
    monkeypatch.setattr(oversight.design_workshop_viewers, "remove_one_viewer", _remove)
    monkeypatch.setattr(oversight.design_workshops, "attach_the_named_designer", _attach)
    monkeypatch.setattr(oversight.design_workshops, "assert_every_designer_may_be_named", _validate)
    monkeypatch.setattr(designer_service, "prefill_from_profile", _prefill)
    monkeypatch.setattr(oversight, "move_the_leads_profile_onto_the_workshop", _move_lead)
    monkeypatch.setattr(oversight, "take_the_designers_name_off_the_workshop", _clear_name)
    monkeypatch.setattr(oversight, "named_designer_rows", _named)
    monkeypatch.setattr(
        oversight,
        "db",
        _Client(designworkshop=_Rows([SimpleNamespace(id="w1", designerName="A. Sharma")])),
    )
    return calls


def _save(user_ids, lead=None, *, designer_name="A. Sharma"):
    workshop = SimpleNamespace(
        id="w1", status="IN_PROGRESS", createdById="creator-1", designerName=designer_name
    )
    return asyncio.run(
        oversight.set_named_designers(
            workshop, user_ids=user_ids, lead_user_id=lead, actor=user("MINISTRY_ADMIN")
        )
    )


def test_dropping_the_lead_while_others_remain_is_refused_and_writes_nothing(team):
    with pytest.raises(HTTPException) as exc:
        _save(["co-1"])
    assert exc.value.status_code == 422
    assert "A. Sharma" in exc.value.detail, "the refusal must name who it is about"
    assert team["removed"] == []
    assert team["added"] == []
    assert team["name_cleared"] == []


def test_an_appointer_may_be_appointed_and_never_by_themselves():
    from app.services import design_workshop_posts as posts
    from app.services.design_workshop_inspectors import INSPECTION_HOLDER_ROLES, INSPECTION_ROLES

    assert oversight.OVERSIGHT_ASSIGNER_ROLES == ASSIGNERS
    assert set(INSPECTION_ROLES) == INSPECTABLE, "the inspector TIER is still the inspector tier"
    shared = oversight.OVERSIGHT_ASSIGNER_ROLES & INSPECTION_HOLDER_ROLES
    assert shared == frozenset(SERVING_ADMINS)
    assert frozenset(SERVING_ADMINS) == posts.SERVING_ADMIN_ROLES
    assert not {"ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR"} & INSPECTION_HOLDER_ROLES

    for post in ("ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR", "INSPECTOR", "DESIGNER"):
        refused = posts.separation_refusals(
            person="Me (me@x.test)", post=post, standing=posts.Standing(), self_appointed=True
        )
        assert len(refused) == 1 and "nobody appoints themselves" in refused[0], post


class _Users:
    def __init__(self, accounts):
        self.by_id = {account.id: account for account in accounts}

    async def find_many(self, where=None, **_kwargs):
        return [self.by_id[uid] for uid in where["id"]["in"] if uid in self.by_id]


class _OversightRows:
    def __init__(self, rows):
        self.rows = list(rows)

    async def find_many(self, where=None, **_kwargs):
        return [r for r in self.rows if r.designWorkshopId == where["designWorkshopId"]]


@pytest.fixture
def slots(monkeypatch: pytest.MonkeyPatch):
    from app.services import access_roster, design_workshop_posts as posts

    accounts = [user(role) for role in ALL_ROLES]

    def run(wanted, *, current=None, inspecting=(), authored=None, appointing=None):
        rows = [
            SimpleNamespace(designWorkshopId="w1", capacity=capacity, userId=holder)
            for capacity, holder in (current or {}).items()
        ]

        async def _barred(emails):
            return set()

        async def _authorship(workshop_id, user_ids):
            return {uid: frozenset(kinds) for uid, kinds in (authored or {}).items()}

        async def _posts(workshop_id, user_ids):
            return {uid: frozenset({posts.INSPECTOR}) for uid in inspecting}

        monkeypatch.setattr(
            oversight,
            "db",
            _Client(user=_Users(accounts), designworkshopoversight=_OversightRows(rows)),
        )
        monkeypatch.setattr(access_roster, "barred_among", _barred)
        monkeypatch.setattr(posts, "authorship_among", _authorship)
        monkeypatch.setattr(posts, "supervisory_posts_among", _posts)
        try:
            asyncio.run(oversight.assert_may_hold("w1", wanted, appointing=appointing))
        except HTTPException as refusal:
            return refusal
        return None

    return run


AD, RD = "ASSISTANT_DIRECTOR", "REGIONAL_DIRECTOR"


def test_naming_yourself_to_a_slot_is_refused_and_keeping_a_slot_you_were_given_is_not(slots):
    refusal = slots({AD: "u-ADMIN"}, appointing="u-ADMIN")
    assert refusal is not None and refusal.status_code == 409
    assert "nobody appoints themselves" in refusal.detail
    assert slots({AD: "u-ADMIN", RD: "u-MINISTRY_ADMIN"}, current={AD: "u-ADMIN"},
                 appointing="u-ADMIN") is None


def test_one_person_in_both_slots_is_refused_once_however_it_arrives(slots):
    both = slots({AD: "u-ADMIN", RD: "u-ADMIN"})
    assert both is not None and both.status_code == 409
    assert both.detail.count("both the Assistant Director and the Regional Director") == 1, (
        "the same fact is said once, not once per slot"
    )
    later = slots({RD: "u-ADMIN"}, current={AD: "u-ADMIN"})
    assert later is not None and later.status_code == 409


def test_the_workshops_inspector_cannot_be_its_supervisor(slots):
    refusal = slots({RD: "u-MASTER_ADMIN"}, inspecting={"u-MASTER_ADMIN"})
    assert refusal is not None and refusal.status_code == 409
    assert "inspects this workshop" in refusal.detail


@pytest.mark.parametrize(
    ("evidence", "phrase"),
    [
        ({"DESIGNER_ACCESS"}, "holds designer access to this workshop"),
        ({"STAGE_WRITES"}, "has written this workshop's stages"),
    ],
)
def test_an_author_cannot_supervise_the_workshop(slots, evidence, phrase):
    refusal = slots({AD: "u-ASSISTANT_DIRECTOR"}, authored={"u-ASSISTANT_DIRECTOR": evidence})
    assert refusal is not None and refusal.status_code == 409
    assert phrase in refusal.detail
    assert "Creating a workshop is not authoring it" in refusal.detail
