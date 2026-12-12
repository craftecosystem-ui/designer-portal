from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services import design_workshop_data as dwd
from app.services.records import _IDENTITY_KEYS
from app.services.stage_schema import EntitySpec, FieldType, stages


def _entity(key: str) -> EntitySpec:
    found = dwd.entity_by_key(key)
    assert found is not None, f"{key} is not in this build's registry"
    return found[1]


def test_a_typed_answer_is_findable_by_the_words_the_designer_typed():
    text = dwd.entry_search_text(
        _entity("workshopSetup"),
        {"workshopTitle": "Indigo dyeing at Barpali", "venue": "Weavers' Service Centre"},
    )
    assert "Indigo dyeing at Barpali" in text
    assert "Weavers' Service Centre" in text


def test_media_references_never_reach_the_column():
    text = dwd.entry_search_text(
        _entity("workshopSetup"),
        {"workshopTitle": "Ikat", "coverPhoto": "cmedia123abc", "sanctionDocument": "dwlocal:xyz"},
    )
    assert text == "Ikat"


def test_a_participants_contact_details_are_never_searchable():
    participant = _entity("participant")
    text = dwd.entry_search_text(
        participant,
        {
            "name": "Rekha Sahu",
            "phone": "9876543210",
            "email": "rekha@example.org",
            "aadhaarNumber": "XXXX XXXX 9012",
            "artisanCardNo": "XXXX XXXX 3456",
        },
    )
    assert "Rekha Sahu" in text, "the NAME is what a researcher searches for and must stay"
    for secret in ("9876543210", "rekha@example.org", "9012", "3456"):
        assert secret not in text


def test_every_identity_key_records_knows_about_is_excluded_here():
    assert set(_IDENTITY_KEYS) <= dwd.UNSEARCHABLE_FIELD_KEYS


def test_the_pehchan_carry_is_excluded_under_the_key_the_registry_actually_uses():
    assert "artisanCardNo" in dwd.UNSEARCHABLE_FIELD_KEYS
    assert "artisanCardNo" not in set(_IDENTITY_KEYS)


def test_no_contact_typed_field_anywhere_in_the_registry_is_searchable():
    contact = {FieldType.PHONE, FieldType.EMAIL}
    for stage in stages():
        for entity in stage.entities:
            for spec in entity.fields:
                if spec.type in contact:
                    assert not dwd._searchable(spec), f"{entity.key}.{spec.key}"


def _custom_spec(**kwargs: Any) -> Any:
    base = {
        "key": "q1",
        "type": FieldType.TEXT,
        "option_label": None,
    }
    base.update(kwargs)
    return SimpleNamespace(**base)


def test_a_custom_field_named_like_an_identity_number_is_still_excluded():
    assert dwd.custom_search_text([_custom_spec(key="phone")], {"phone": "9876543210"}) == ""
