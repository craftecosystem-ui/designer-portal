from __future__ import annotations

import app.services.stage_definitions  # noqa: F401
from app.schemas.designers import ADDRESS_LINE_PLAIN_MAX, DesignerProfileUpdate
from app.services.designers import PREFILL_MAP, PROFILE_FIELDS
from app.services.stage_schema import (
    STAGES,
)


def test_the_wire_body_accepts_every_column_the_prefill_reads():
    body_fields = set(DesignerProfileUpdate.model_fields)
    unsendable = sorted(set(PROFILE_FIELDS) - body_fields)
    assert unsendable == [], (
        "PROFILE_FIELDS names columns DesignerProfileUpdate cannot carry: "
        + ", ".join(unsendable)
        + ". They would be readable, unwritable, and prefilled as blank into every report."
    )


KNOWN_PREFILL_GAPS: dict[str, str] = {
    "phone": "no bound below designerPhone's 20 and no PHONE_IN check",
    "email": "unbounded, while designerEmail is bounded at 180",
    "pincode": "no PINCODE check, while designerPincode declares one",
}


VALIDATED_BODY_CEILINGS: dict[str, int] = {"addressLine": ADDRESS_LINE_PLAIN_MAX}


def _body_max_length(column: str) -> int:
    if column in VALIDATED_BODY_CEILINGS:
        return VALIDATED_BODY_CEILINGS[column]
    info = DesignerProfileUpdate.model_fields[column]
    for constraint in info.metadata:
        bound = getattr(constraint, "max_length", None)
        if bound is not None:
            return int(bound)
    return 0


def test_no_profile_column_is_bounded_wider_than_the_stage_box_it_seeds():
    stage_fields = {}
    for stage in STAGES:
        for entity in stage.entities:
            for field in entity.fields:
                stage_fields.setdefault(field.key, field)

    wider = {}
    for column, field_key in PREFILL_MAP:
        field = stage_fields[field_key]
        if not field.max_length:
            continue
        body_bound = _body_max_length(column)
        if body_bound == 0 or body_bound > field.max_length:
            wider[column] = (body_bound, field_key, field.max_length)

    unexpected = sorted(set(wider) - set(KNOWN_PREFILL_GAPS))
    assert unexpected == [], (
        "these profile columns accept more than the stage box they are copied into: "
        + ", ".join(
            f"{c} (body {wider[c][0] or 'unbounded'} -> {wider[c][1]} {wider[c][2]})"
            for c in unexpected
        )
        + ". _seed_prefill discards validate_entry's errors, so the over-long value is dropped and "
        "the report line is blank while the Designer Page still shows it. Narrow the body in "
        "app/schemas/designers.py — the way experienceYears already is — or add the column to "
        "KNOWN_PREFILL_GAPS with what it costs."
    )
