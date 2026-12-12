from __future__ import annotations

import inspect
from types import SimpleNamespace
from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401
from app.api.routes import design_workshops as routes
from app.services import design_workshops as service

pytestmark = pytest.mark.anyio

STAGE_1 = "WORKSHOP_SETUP"
ACTOR = SimpleNamespace(id="admin-1", name="Sunil Patnaik", role="ADMIN")
DESIGNER_ID = "designer-1"
CREATOR_ID = ACTOR.id

CO_DESIGNER_ID = "designer-2"

PROFILES: dict[str, dict[str, Any]] = {
    ACTOR.id: {
        "designerName": "Sunil Patnaik",
        "designerInstitution": "Directorate of Handicrafts, Bhubaneswar",
        "designerProfile": "Twenty years administering cluster development programmes.",
        "designerExperience": 20,
    },
    DESIGNER_ID: {
        "designerName": "Meera Kanungo",
        "designerInstitution": "NIFT Bhubaneswar",
        "designerProfile": "Twelve years of ikat and tie-and-dye across western Odisha.",
        "designerExperience": 12,
    },
    CO_DESIGNER_ID: {
        "designerName": "Rukmini Behera",
        "designerInstitution": "Sambalpur Handloom Cooperative",
        "designerProfile": "Nine years of dhokra casting and bell metal in Dhenkanal.",
        "designerExperience": 9,
    },
    "designer-with-no-profile": {},
}


@pytest.fixture
def anyio_backend():
    return "asyncio"


class _StageEntryTable:
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    async def create(self, data: dict[str, Any]) -> Any:
        self.rows.append(data)
        return SimpleNamespace(id=f"entry-{len(self.rows)}")


class _WorkshopTable:
    def __init__(self, record: Any) -> None:
        self._record = record
        self.updates: list[dict[str, Any]] = []

    async def update(self, where: dict[str, Any], data: dict[str, Any]) -> Any:
        self.updates.append(data)
        return SimpleNamespace(**{**vars(self._record), **data})


class _StubDb:
    def __init__(self, record: Any) -> None:
        self.dwstageentry = _StageEntryTable()
        self.designworkshop = _WorkshopTable(record)


async def _seed(
    monkeypatch: Any, *, designer_id: str | None, extra: dict[str, Any] | None = None
) -> tuple[_StubDb, list[str]]:
    asked: list[str] = []

    async def _profile(user_id: str) -> dict[str, Any]:
        asked.append(user_id)
        return dict(PROFILES.get(user_id, {}))

    swallowed: list[Any] = []
    monkeypatch.setattr(service, "prefill_from_profile", _profile)
    monkeypatch.setattr(service.logger, "exception", lambda *a, **k: swallowed.append((a, k)))
    record = SimpleNamespace(id="ws-1", title="Ikat cluster fortnight", createdById=CREATOR_ID)
    db = _StubDb(record)
    monkeypatch.setattr(service, "db", db)

    await service.seed_designer_prefill(record, ACTOR, designer_id=designer_id, extra=extra)
    assert swallowed == [], (
        f"the prefill swallowed {swallowed!r}. Its blanket `except` exists so a convenience value "
        "can never fail a create, which also means a broken stub or a genuine regression surfaces "
        "as an empty stage rather than as an error — so it is asserted rather than trusted."
    )
    return db, asked


def _entry(db: _StubDb, stage_key: str) -> dict[str, Any]:
    rows = [row for row in db.dwstageentry.rows if row["stageKey"] == stage_key]
    assert len(rows) == 1, (
        f"expected exactly one seeded row for {stage_key}, got {len(rows)}; the seed wrote "
        f"{[row['stageKey'] for row in db.dwstageentry.rows]}"
    )
    row = dict(rows[0])
    for key in ("data", "fieldProvenance"):
        row[key] = getattr(row[key], "data", row[key])
    return row


def _every_seeded_value(db: _StubDb) -> str:
    return str([getattr(row["data"], "data", row["data"]) for row in db.dwstageentry.rows])


async def test_naming_a_designer_copies_THEIR_profile_and_never_asks_about_the_admin(monkeypatch):
    db, asked = await _seed(monkeypatch, designer_id=DESIGNER_ID)

    assert asked == [DESIGNER_ID], (
        f"the prefill asked about {asked}. It must ask about the NAMED DESIGNER and nobody else — "
        "an extra read of the creator's profile is a fallback, and a fallback here puts the admin's "
        "name back on the cover of a report submitted to a ministry."
    )
    stage_1 = _entry(db, STAGE_1)["data"]
    assert stage_1["designerName"] == "Meera Kanungo"
    assert stage_1["designerInstitution"] == "NIFT Bhubaneswar"
    assert "Sunil Patnaik" not in _every_seeded_value(db), (
        "the admin's name reached a stage entry; every surface that prints a designer reads these "
        "rows with no special case at all"
    )


async def test_a_named_designer_with_no_profile_leaves_the_box_EMPTY_and_does_not_fall_back(
    monkeypatch,
):
    db, asked = await _seed(monkeypatch, designer_id="designer-with-no-profile")

    assert asked == ["designer-with-no-profile"], (
        f"asked about {asked}; a second read is the fallback this test exists to refuse"
    )
    assert db.dwstageentry.rows == [], (
        "a named designer with no profile must leave the designer block empty. These rows were "
        f"written instead: {db.dwstageentry.rows}"
    )
    assert db.designworkshop.updates == [], "and no promoted column may be written either"


async def test_the_row_is_authored_by_the_ADMIN_and_never_by_the_designer(monkeypatch):
    db, _ = await _seed(monkeypatch, designer_id=DESIGNER_ID)

    row = _entry(db, STAGE_1)
    assert row["createdById"] == ACTOR.id, "the row was created by the admin, because it was"
    stamp = row["fieldProvenance"]["designerName"]
    assert stamp["by"] == ACTOR.id
    assert stamp["byName"] == ACTOR.name
    assert stamp["source"] == "designer", (
        "`designer` is the source meaning 'a person working on this workshop set this'. A third "
        "source would need Android and the web to learn a new word in the same release."
    )
    assert stamp["by"] != DESIGNER_ID, (
        "stamping the designer would claim they set a value they have not seen — a fabricated audit "
        "trail on a ministry document, indistinguishable on screen from a real one"
    )


def test_the_create_route_settles_eligibility_BEFORE_it_writes_the_workshop_row():
    source = inspect.getsource(routes.create_design_workshop)
    validate_at = source.index("await assert_every_designer_may_be_named(")
    create_at = source.index("await db.designworkshop.create(")
    grant_at = source.index("await attach_the_named_designers(")

    assert validate_at < create_at, (
        "the eligibility check moved below the create, so a refused designer id now leaves an "
        "orphan draft behind on every retry"
    )
    assert create_at < grant_at, (
        "the grant needs the workshop's id, so it cannot precede the create — if this fails, the "
        "reading of this route has changed by more than an ordering"
    )


def test_the_grant_loop_adds_and_can_never_REPLACE():
    body = inspect.getsource(service.attach_the_named_designers)
    assert "replace_viewers" not in body, (
        "the grant loop reached for the whole-set replace, which deletes the viewer rows it did "
        "not read — see services/design_workshop_access.add_one_viewer"
    )
    assert "add_one_viewer" in inspect.getsource(service.attach_the_named_designer)


async def test_a_grant_that_fails_PART_WAY_does_not_pretend_the_create_succeeded(monkeypatch):
    written: list[str] = []
    logged: list[Any] = []

    async def _add(tx: Any, *, workshop_id: str, user_id: str, **kwargs: Any) -> None:
        if user_id == CO_DESIGNER_ID:
            raise RuntimeError("driver went away")
        written.append(user_id)

    monkeypatch.setattr(service, "add_one_viewer", _add)
    monkeypatch.setattr(service.logger, "exception", lambda *a, **k: logged.append((a, k)))

    with pytest.raises(RuntimeError):
        await service.attach_the_named_designers(
            "ws-1",
            [DESIGNER_ID, CO_DESIGNER_ID],
            granted_by_id=ACTOR.id,
            creator_id=CREATOR_ID,
        )
    assert written == [DESIGNER_ID]
    assert logged, "the partial grant was neither raised to the caller nor written to the log"
    assert DESIGNER_ID in str(logged[0]), (
        "the log line must name the ids that DID get rows; 'granting failed' on its own tells an "
        "operator nothing about how much of the team is on the workshop"
    )
