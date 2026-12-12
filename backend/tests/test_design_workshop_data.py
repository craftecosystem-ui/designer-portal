from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from app.services import design_workshop_data as dwd
from app.services.stage_schema import stage_by_number


def _entry(entity_key: str, data: dict[str, Any], *, entry_id: str = "e1", ordinal: int = 0) -> Any:
    return SimpleNamespace(id=entry_id, entityKey=entity_key, data=data, ordinal=ordinal)


def _workshop() -> Any:
    return SimpleNamespace(
        id="dw_1",
        title="Ikat in Barpali",
        workshopCode="DCH/2026/017",
        workshopKind="DESIGN_PROTOTYPE_DEVELOPMENT",
        scheme="NHDP",
        craftName="Ikat",
        clusterName="Barpali",
        state="Odisha",
        district="Bargarh",
        venue="Weavers' Service Centre",
        startDate=None,
        endDate=None,
        designerName="Rekha Sahu",
        status="IN_PROGRESS",
    )


def test_a_media_field_is_a_count_and_its_ids_never_a_url():
    entity = stage_by_number(4).entity("clusterBackground")
    assert entity is not None
    spec = next(f for f in entity.fields if f.key == "lostCraftPhotos")
    assert dwd.cell(spec, ["m1", "m2", "m3"]) == "3: m1, m2, m3"
    assert dwd.cell(spec, []) == ""
    assert dwd.cell(spec, None) == ""
    assert "http" not in dwd.cell(spec, ["m1"])


def test_an_unanswered_entity_yields_NO_ROW_rather_than_a_row_of_blanks():
    entity = stage_by_number(11).entity("sketch")
    assert entity is not None
    assert dwd.entity_rows(entity, [], dwd.workshop_identity(_workshop())) == []


def test_a_row_written_against_a_newer_registry_is_COUNTED_not_dropped():
    grouped, unknown = dwd.flatten(
        _workshop(),
        [
            _entry("sketch", {"name": "known"}),
            _entry("somethingFromTheFuture", {"x": 1}, entry_id="f1"),
            _entry("somethingFromTheFuture", {"x": 2}, entry_id="f2"),
        ],
    )
    assert "sketch" in grouped
    assert unknown == (dwd.UnknownEntity(entity_key="somethingFromTheFuture", rows=2),)


def test_custom_answers_without_their_definition_are_counted_as_unreadable():
    grouped, unknown = dwd.flatten(_workshop(), [_entry(dwd.CUSTOM_ENTITY_KEY, {"f_1": "Indigo"})])
    assert dwd.CUSTOM_ENTITY_KEY not in grouped
    assert unknown == (dwd.UnknownEntity(entity_key=dwd.CUSTOM_ENTITY_KEY, rows=1),)
