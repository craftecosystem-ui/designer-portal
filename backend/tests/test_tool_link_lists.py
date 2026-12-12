import asyncio
import pathlib
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas.records import ToolCreate, ToolUpdate


class _Row:
    def __init__(self, **columns):
        self.__dict__.update(columns)

    def __getattr__(self, name):
        return None


class _Writes:
    def __init__(self, row: Any = None, rows: list[Any] | None = None):
        self.row = row
        self.rows = rows if rows is not None else []
        self.created: list[Any] = []
        self.created_many: list[list[dict[str, Any]]] = []
        self.deleted_many: list[dict[str, Any]] = []
        self.updated: list[tuple[Any, Any]] = []
        self.queried: list[Any] = []

    async def create(self, data, **_kwargs):
        self.created.append(data)
        return self.row if self.row is not None else _Row(id="tol_1", **data)

    async def update(self, where, data, **_kwargs):
        self.updated.append((where, data))
        return self.row if self.row is not None else _Row(id=where["id"], **data)

    async def create_many(self, data, **_kwargs):
        self.created_many.append(list(data))
        return len(data)

    async def delete_many(self, where, **_kwargs):
        self.deleted_many.append(where)
        return 0

    async def find_many(self, where=None, **_kwargs):
        self.queried.append(where)
        return list(self.rows)

    async def find_unique(self, where, **_kwargs):
        return self.row if self.row is not None else _Row(id=where["id"])


class _Client(SimpleNamespace):
    def __init__(self, **delegates):
        super().__init__(**delegates)
        self.tx_client = SimpleNamespace(
            recordrevision=_Writes(),
            **{
                name: _Writes(row=value.row, rows=list(value.rows))
                for name, value in delegates.items()
            },
        )
        self.tx_entered = 0

    def tx(self, *_args, **_kwargs) -> Any:
        outer = self

        class _Tx:
            async def __aenter__(self) -> Any:
                outer.tx_entered += 1
                return outer.tx_client

            async def __aexit__(self, *_exc: object) -> bool:
                return False

        return _Tx()


class _Payload:
    def __init__(self, fields: dict[str, Any], **attributes):
        self._fields = dict(fields)
        self.dumped_with: dict[str, Any] = {}
        self.model_fields_set = set(fields)
        for name, value in attributes.items():
            setattr(self, name, value)

    def __getattr__(self, name):
        return self._fields.get(name)

    def model_dump(self, **kwargs):
        self.dumped_with = kwargs
        excluded = kwargs.get("exclude") or set()
        return {k: v for k, v in self._fields.items() if k not in excluded}


def _editor(user_id: str = "usr_7"):
    return _Row(id=user_id, name="R. Menon", role="RESEARCHER")


async def _privileged(_record, _user, _data, _kind, *, client=None, derived=()):
    return True


async def _unprivileged(_record, _user, _data, _kind, *, client=None, derived=()):
    return False


async def _no_status_policy(*_args, **_kwargs):
    return None


def _craft(craft_id: str, name: str) -> _Row:
    return _Row(id=craft_id, name=name)


def _artisan(artisan_id: str, created_by: str = "usr_7") -> _Row:
    return _Row(id=artisan_id, name=f"Artisan {artisan_id}", createdById=created_by)


@pytest.fixture(autouse=True)
def _no_merged_artisans(monkeypatch):
    from app.api.routes import tools

    async def _same_payload(data, **_kw):
        return data

    async def _same_ids(ids, **_kw):
        return ids

    monkeypatch.setattr(tools, "redirect_payload", _same_payload)
    monkeypatch.setattr(tools, "redirect_ids", _same_ids)


def _drive_create(
    monkeypatch,
    fields: dict[str, Any],
    *,
    crafts: list[_Row] | None = None,
    artisans: list[_Row] | None = None,
    user: Any = None,
) -> tuple[_Client, dict[str, Any], list[Any]]:
    from app.api.routes import tools

    stored = _Row(id="tol_1")
    client = _Client(
        tooldocumentation=_Writes(row=stored),
        craft=_Writes(rows=crafts or []),
        artisan=_Writes(rows=artisans or []),
        toolcraft=_Writes(),
        toolartisan=_Writes(),
    )
    hydrated: list[Any] = []

    async def _no_replay(*_args, **_kwargs):
        return None

    async def _attach(data):
        return data

    async def _hydrate(rows, relations):
        hydrated.append(tuple(rel.field for rel in relations))

    async def _no_workshop(*_args, **_kwargs):
        return None

    monkeypatch.setattr(tools, "db", client)
    monkeypatch.setattr(tools, "client_key_replay", _no_replay)
    monkeypatch.setattr(tools, "attach_location", _attach)
    monkeypatch.setattr(tools, "enforce_workshop_submission", _no_workshop)
    monkeypatch.setattr(tools, "assert_payload_workshop", _no_workshop)
    monkeypatch.setattr(tools, "stamp_workshop_submission", lambda *a, **k: None)
    monkeypatch.setattr(tools, "apply_status_policy_create", lambda *a, **k: None)
    monkeypatch.setattr(tools, "pin_pending_if_late", lambda *a, **k: None)
    monkeypatch.setattr(tools, "hydrate_relations", _hydrate)
    monkeypatch.setattr(tools, "public_encode", lambda row, _viewer=None, **_kw: row)

    payload = _Payload(fields, clientKey=None)
    asyncio.run(tools.create_tool(payload, user or _editor()))
    return client, client.tooldocumentation.created[0], hydrated


def _link(**columns) -> _Row:
    return _Row(toolId="tol_1", **columns)


def _drive_patch(
    monkeypatch,
    fields: dict[str, Any],
    *,
    stored: _Row | None = None,
    crafts: list[_Row] | None = None,
    artisans: list[_Row] | None = None,
    craft_links: list[_Row] | None = None,
    artisan_links: list[_Row] | None = None,
    user: Any = None,
    guard: Any = None,
) -> tuple[_Client, dict[str, Any]]:
    from app.api.routes import tools

    record = stored if stored is not None else _Row(id="tol_1", createdById="usr_7")
    client = _Client(
        tooldocumentation=_Writes(row=record),
        craft=_Writes(rows=crafts or []),
        artisan=_Writes(rows=artisans or []),
        toolcraft=_Writes(rows=craft_links or []),
        toolartisan=_Writes(rows=artisan_links or []),
    )

    async def _require_record(_delegate, _record_id):
        return record

    async def _attach(data):
        return data

    async def _no_media_urls(_viewer):
        return set()

    async def _no_workshop(*_args, **_kwargs):
        return None

    monkeypatch.setattr(tools, "db", client)
    monkeypatch.setattr(tools, "require_record", _require_record)
    monkeypatch.setattr(tools, "attach_location", _attach)
    monkeypatch.setattr(tools, "guard_record_edit", guard or _privileged)
    monkeypatch.setattr(tools, "apply_status_policy_update", _no_status_policy)
    monkeypatch.setattr(tools, "assert_payload_workshop", _no_workshop)
    monkeypatch.setattr(tools, "stamp_workshop_submission", lambda *a, **k: None)
    monkeypatch.setattr(tools, "pin_pending_if_late", lambda *a, **k: None)
    monkeypatch.setattr(tools, "media_url_owners", _no_media_urls)
    monkeypatch.setattr(tools, "public_encode", lambda row, _viewer=None, **_kw: row)

    payload = _Payload(fields)
    asyncio.run(tools.update_tool("tol_1", payload, user or _editor()))
    written = client.tx_client.tooldocumentation.updated
    return client, (written[0][1] if written else {})


VALID_LOCATION = {
    "latitude": 26.9124,
    "longitude": 75.7873,
    "state": "Rajasthan",
    "district": "Jaipur",
    "village": "Bagru",
}
MINIMAL_TOOL = {
    "craftName": "Bandhani",
    "place": "Bagru",
    "artisanName": "L. Devi",
    "toolkitName": "Pit Loom",
    "location": VALID_LOCATION,
}


@pytest.mark.parametrize("model", [ToolCreate, ToolUpdate], ids=["create", "update"])
@pytest.mark.parametrize("key", ["craftIds", "artisanIds"])
def test_an_explicit_null_is_refused_rather_than_read_as_absent(model, key):
    body = dict(MINIMAL_TOOL) if model is ToolCreate else {}
    body[key] = None
    with pytest.raises(ValidationError) as excinfo:
        model.model_validate(body)
    message = str(excinfo.value)
    assert key in message
    assert "send [] to clear the links" in message


def test_a_craft_id_the_caller_cannot_see_is_a_404_before_any_write(monkeypatch):
    with pytest.raises(HTTPException) as excinfo:
        _drive_create(
            monkeypatch,
            dict(MINIMAL_TOOL, craftIds=["c1", "c_gone"], location=None),
            crafts=[_craft("c1", "Bandhani")],
        )
    assert excinfo.value.status_code == 404
    assert excinfo.value.detail == "Record not found"


def test_an_artisan_id_the_caller_cannot_see_is_a_404_before_any_write(monkeypatch):
    with pytest.raises(HTTPException) as excinfo:
        _drive_create(
            monkeypatch,
            dict(MINIMAL_TOOL, artisanIds=["a1", "a_gone"], location=None),
            artisans=[_artisan("a1")],
        )
    assert excinfo.value.status_code == 404


def test_the_404_leaves_no_row_and_no_link_behind(monkeypatch):
    from app.api.routes import tools

    client = _Client(
        tooldocumentation=_Writes(row=_Row(id="tol_1")),
        craft=_Writes(rows=[]),
        artisan=_Writes(rows=[]),
        toolcraft=_Writes(),
        toolartisan=_Writes(),
    )

    async def _no_replay(*_args, **_kwargs):
        return None

    async def _attach(data):
        return data

    async def _no_workshop(*_args, **_kwargs):
        return None

    monkeypatch.setattr(tools, "db", client)
    monkeypatch.setattr(tools, "client_key_replay", _no_replay)
    monkeypatch.setattr(tools, "attach_location", _attach)
    monkeypatch.setattr(tools, "enforce_workshop_submission", _no_workshop)
    monkeypatch.setattr(tools, "assert_payload_workshop", _no_workshop)

    with pytest.raises(HTTPException):
        asyncio.run(
            tools.create_tool(
                _Payload(dict(MINIMAL_TOOL, craftIds=["c_gone"], location=None), clientKey=None),
                _editor(),
            )
        )
    assert client.tooldocumentation.created == []
    assert client.toolcraft.created_many == []


def test_a_non_owner_may_only_link_artisans_they_created(monkeypatch):

    async def _no_tier(*_args, **_kwargs):
        return "VIEW"

    monkeypatch.setattr("app.services.access.effective_tier_for_record", _no_tier)
    monkeypatch.setattr("app.core.deps.is_content_admin", lambda _user: False)

    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"artisanIds": ["a_theirs"]},
            stored=_Row(id="tol_1", createdById="somebody_else"),
            artisans=[_artisan("a_theirs", created_by="somebody_else")],
            user=_editor("usr_7"),
        )
    assert excinfo.value.status_code == 403
    assert "you may only assign it to your own artisans" in excinfo.value.detail


def _crafts_joining_to(total: int, count: int = 6) -> list[_Row]:
    body = total - 2 * (count - 1)
    base, extra = divmod(body, count)
    return [
        _craft(f"c{index}", f"Craft{index}".ljust(base + (1 if index < extra else 0), "x"))
        for index in range(count)
    ]


def test_a_selection_whose_joined_name_crosses_the_bound_is_refused_before_any_write(monkeypatch):
    from app.schemas.records import TOOL_CRAFT_NAME_MAX_LENGTH

    crafts = _crafts_joining_to(TOOL_CRAFT_NAME_MAX_LENGTH + 1)
    with pytest.raises(HTTPException) as excinfo:
        _drive_create(
            monkeypatch,
            dict(MINIMAL_TOOL, craftIds=[craft.id for craft in crafts], location=None),
            crafts=crafts,
        )
    assert excinfo.value.status_code == 422
    assert str(TOOL_CRAFT_NAME_MAX_LENGTH) in excinfo.value.detail
    assert str(len(crafts)) in excinfo.value.detail


def test_the_over_long_selection_leaves_no_row_and_no_link_behind(monkeypatch):
    from app.api.routes import tools
    from app.schemas.records import TOOL_CRAFT_NAME_MAX_LENGTH

    crafts = _crafts_joining_to(TOOL_CRAFT_NAME_MAX_LENGTH + 40)
    client = _Client(
        tooldocumentation=_Writes(row=_Row(id="tol_1")),
        craft=_Writes(rows=crafts),
        artisan=_Writes(rows=[]),
        toolcraft=_Writes(),
        toolartisan=_Writes(),
    )

    async def _no_replay(*_args, **_kwargs):
        return None

    async def _attach(data):
        return data

    async def _no_workshop(*_args, **_kwargs):
        return None

    monkeypatch.setattr(tools, "db", client)
    monkeypatch.setattr(tools, "client_key_replay", _no_replay)
    monkeypatch.setattr(tools, "attach_location", _attach)
    monkeypatch.setattr(tools, "enforce_workshop_submission", _no_workshop)
    monkeypatch.setattr(tools, "assert_payload_workshop", _no_workshop)

    body = dict(MINIMAL_TOOL, craftIds=[craft.id for craft in crafts], location=None)
    with pytest.raises(HTTPException):
        asyncio.run(tools.create_tool(_Payload(body, clientKey=None), _editor()))
    assert client.tooldocumentation.created == []
    assert client.toolcraft.created_many == []


def test_the_patch_is_refused_above_the_transaction_so_nothing_is_replaced(monkeypatch):
    from app.schemas.records import TOOL_CRAFT_NAME_MAX_LENGTH

    crafts = _crafts_joining_to(TOOL_CRAFT_NAME_MAX_LENGTH + 1)
    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"craftIds": [craft.id for craft in crafts]},
            crafts=crafts,
            craft_links=[_link(id="lnk_1", craftId="c0")],
        )
    assert excinfo.value.status_code == 422


def test_an_empty_list_deletes_every_link_row_and_writes_none(monkeypatch):
    client, _data = _drive_patch(monkeypatch, {"craftIds": [], "artisanIds": []})
    assert client.tx_client.toolcraft.deleted_many == [{"toolId": "tol_1"}]
    assert client.tx_client.toolcraft.created_many == []
    assert client.tx_client.toolartisan.deleted_many == [{"toolId": "tol_1"}]
    assert client.tx_client.toolartisan.created_many == []


def test_a_patch_replaces_the_set_rather_than_adding_to_it(monkeypatch):
    client, _data = _drive_patch(
        monkeypatch,
        {"craftIds": ["c3", "c1"]},
        crafts=[_craft("c1", "Block Printing"), _craft("c3", "Kalamkari")],
    )
    assert client.tx_client.toolcraft.deleted_many == [{"toolId": "tol_1"}]
    assert client.tx_client.toolcraft.created_many == [
        [{"toolId": "tol_1", "craftId": "c3"}, {"toolId": "tol_1", "craftId": "c1"}]
    ]


def test_an_empty_list_from_a_non_owner_is_refused_and_deletes_nothing(monkeypatch):
    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"craftIds": [], "artisanIds": []},
            stored=_Row(id="tol_1", createdById="somebody_else"),
            craft_links=[_link(craftId="c1"), _link(craftId="c2")],
            artisan_links=[_link(artisanId="a1")],
            user=_editor("usr_7"),
            guard=_unprivileged,
        )
    assert excinfo.value.status_code == 403
    assert "crafts" in excinfo.value.detail


def test_the_refused_wipe_leaves_the_link_rows_where_they_were(monkeypatch):
    captured: list[_Client] = []
    original = _Client.__init__

    def _remember(self, **delegates):
        original(self, **delegates)
        captured.append(self)

    monkeypatch.setattr(_Client, "__init__", _remember)
    with pytest.raises(HTTPException):
        _drive_patch(
            monkeypatch,
            {"artisanIds": []},
            stored=_Row(id="tol_1", createdById="somebody_else"),
            artisan_links=[_link(artisanId="a1")],
            user=_editor("usr_7"),
            guard=_unprivileged,
        )
    client = captured[0]
    assert client.tx_client.toolartisan.deleted_many == []
    assert client.toolartisan.deleted_many == []


def test_the_second_door_on_the_craft_half_is_shut_too(monkeypatch):
    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"craftIds": ["c1"]},
            stored=_Row(id="tol_1", createdById="somebody_else", craftId="c1", craftName="Bandhani"),
            crafts=[_craft("c1", "Bandhani")],
            craft_links=[_link(craftId="c1"), _link(craftId="c2")],
            user=_editor("usr_7"),
            guard=_unprivileged,
        )
    assert excinfo.value.status_code == 403
    assert "crafts" in excinfo.value.detail


def test_clearing_the_links_writes_an_audit_row_naming_what_was_deleted(monkeypatch):
    client, _data = _drive_patch(
        monkeypatch,
        {"craftIds": [], "artisanIds": []},
        craft_links=[_link(craftId="c2"), _link(craftId="c1")],
        artisan_links=[_link(artisanId="a1")],
        guard=_privileged,
    )
    written = client.tx_client.recordrevision.created
    assert len(written) == 1
    payload = getattr(written[0]["changes"], "data", written[0]["changes"])
    assert payload["craftIds"] == {"old": ["c1", "c2"], "new": []}
    assert payload["artisanIds"] == {"old": ["a1"], "new": []}
    assert written[0]["recordId"] == "tol_1"
    assert written[0]["editedById"] == "usr_7"


def test_adding_somebody_elses_artisan_is_still_refused(monkeypatch):

    async def _no_tier(*_args, **_kwargs):
        return "VIEW"

    async def _no_rank(*_args, **_kwargs):
        return False

    monkeypatch.setattr("app.services.access.effective_tier_for_record", _no_tier)
    monkeypatch.setattr("app.core.deps.may_edit_lower_ranked_record", _no_rank)
    monkeypatch.setattr("app.core.deps.is_content_admin", lambda _user: False)

    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"artisanIds": ["a_theirs", "a_new"]},
            stored=_Row(id="tol_1", createdById="somebody_else"),
            artisans=[
                _artisan("a_theirs", created_by="somebody_else"),
                _artisan("a_new", created_by="somebody_else"),
            ],
            artisan_links=[_link(artisanId="a_theirs")],
            user=_editor("usr_7"),
            guard=_unprivileged,
        )
    assert excinfo.value.status_code == 403
    assert "you may only assign it to your own artisans" in excinfo.value.detail


def test_an_id_that_names_no_visible_artisan_is_a_404_even_when_it_is_already_linked(monkeypatch):

    async def _no_tier(*_args, **_kwargs):
        return "VIEW"

    async def _no_rank(*_args, **_kwargs):
        return False

    monkeypatch.setattr("app.services.access.effective_tier_for_record", _no_tier)
    monkeypatch.setattr("app.core.deps.may_edit_lower_ranked_record", _no_rank)
    monkeypatch.setattr("app.core.deps.is_content_admin", lambda _user: False)

    with pytest.raises(HTTPException) as excinfo:
        _drive_patch(
            monkeypatch,
            {"artisanIds": ["a_gone"]},
            stored=_Row(id="tol_1", createdById="somebody_else"),
            artisans=[],
            artisan_links=[_link(artisanId="a_gone")],
            user=_editor("usr_7"),
            guard=_unprivileged,
        )
    assert excinfo.value.status_code == 404


BACKEND = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = BACKEND / "prisma" / "migrations" / "20260915100000_tool_craft_links" / "migration.sql"
def _sql() -> str:
    return "\n".join(
        line
        for line in MIGRATION.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("--")
    )


def test_the_migration_is_additive_and_touches_no_existing_table():
    body = _sql()
    assert "DROP " not in body.upper()
    alters = [line.strip() for line in body.splitlines() if line.strip().startswith("ALTER TABLE")]
    assert alters and all(line.startswith('ALTER TABLE "ToolCraft" ADD CONSTRAINT') for line in alters), alters
    assert body.count("INSERT INTO") == 1
    assert 'INSERT INTO "ToolCraft"' in body


def test_the_migration_is_re_runnable_and_never_concurrent():
    body = _sql()
    assert "CONCURRENTLY" not in body
    assert body.count("IF NOT EXISTS") >= 3
    assert body.count("FROM pg_constraint WHERE conname") == 2
