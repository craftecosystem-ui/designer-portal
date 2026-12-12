import json
import pathlib
from contextlib import contextmanager

import pytest

import app.services.stage_definitions  # noqa: F401
from app.services import stage_schema
from app.services.stage_schema import (
    STAGES,
    FieldSpec,
    FieldType,
    TextFormat,
    Tier,
    all_entities,
    coerce_value,
    field_to_dict,
    stage_completeness,
    validate_entry,
    validate_registry,
)


@contextmanager
def _swapped_attrs(spec, **attrs):
    before = {name: getattr(spec, name) for name in attrs}
    for name, value in attrs.items():
        object.__setattr__(spec, name, value)
    try:
        yield
    finally:
        for name, value in before.items():
            object.__setattr__(spec, name, value)


def test_registry_is_sound():
    problems = validate_registry()
    assert problems == [], "\n".join(problems)


def test_entity_keys_are_globally_unique():
    keys = [e.key for _s, e in all_entities()]
    assert len(keys) == len(set(keys))


def test_only_basic_fields_are_required():
    for _spec, entity in all_entities():
        for f in entity.fields:
            if f.required:
                assert f.tier is Tier.BASIC, f"{entity.key}.{f.key} is {f.tier.value}"


def _f(key="x", label="X", type=FieldType.TEXT, **kw) -> FieldSpec:
    return FieldSpec(key=key, label=label, type=type, **kw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1,250.10", "1250.10"), ("₹500", "500.00"), ("0", "0.00")],
)
def test_money_is_stored_as_a_two_place_string(raw, expected):
    spec = _f(type=FieldType.MONEY, min_value=0)
    assert coerce_value(spec, raw) == (expected, None)


def test_money_rejects_nonsense_and_out_of_range():
    spec = _f(label="Material cost", type=FieldType.MONEY, min_value=0)
    assert coerce_value(spec, "abc")[1] is not None
    assert coerce_value(spec, -5)[1] == "Material cost must be at least 0"


@pytest.mark.parametrize(
    "raw",
    ["NaN", "-Infinity", float("nan")],
)
@pytest.mark.parametrize("kind", [FieldType.MONEY, FieldType.DECIMAL, FieldType.PERCENT])
def test_a_number_that_is_not_a_number_is_refused(kind, raw):
    value, error = coerce_value(_f(label="Cost", type=kind, min_value=0), raw)
    assert value is None
    assert error == "Cost is not a valid number"


def test_enum_membership_is_enforced():
    spec = _f(label="Category", type=FieldType.ENUM, enum="PRODUCT_CATEGORY")
    assert coerce_value(spec, "SAREE") == ("SAREE", None)
    assert coerce_value(spec, "NOPE")[1] is not None


def test_multi_enum_rejects_any_unknown_member():
    spec = _f(type=FieldType.MULTI_ENUM, enum="MARKET_CHANNEL")
    assert coerce_value(spec, ["EMPORIUM", "ONLINE"]) == (["EMPORIUM", "ONLINE"], None)
    assert coerce_value(spec, ["EMPORIUM", "NOPE"])[1] is not None


def test_multi_value_field_rejects_a_scalar():
    assert coerce_value(_f(type=FieldType.TAGS), "not a list")[1] is not None


def test_a_multi_valued_field_is_bounded_in_both_directions():
    tags = _f(type=FieldType.TAGS, label="Tags")
    assert coerce_value(tags, ["a"] * stage_schema.DEFAULT_MAX_ITEMS)[1] is None
    assert coerce_value(tags, ["a"] * (stage_schema.DEFAULT_MAX_ITEMS + 1)) == (
        None, f"Tags may hold at most {stage_schema.DEFAULT_MAX_ITEMS} entries"
    )
    assert coerce_value(tags, ["x" * stage_schema.DEFAULT_MAX_ITEM_CHARS])[1] is None
    assert "longer than" in coerce_value(
        tags, ["ok", "x" * (stage_schema.DEFAULT_MAX_ITEM_CHARS + 1)]
    )[1]
    multi = _f(type=FieldType.MULTI_ENUM, enum="MARKET_CHANNEL", label="Channels")
    assert coerce_value(multi, ["EMPORIUM"] * 5_000)[1] is not None


CAPPED_GALLERIES: dict[str, int] = {
    "motifPhotos": 25,
    "contemporaryMotifPhotos": 25,
    "lostCraftPhotos": 25,
}

FLOORED_GALLERIES: dict[str, int] = {
    "motifPhotos": 25,
    "contemporaryMotifPhotos": 25,
}


def test_the_capped_motif_galleries_refuse_the_twenty_sixth_photograph():
    background = _entity("clusterBackground")
    for key, cap in CAPPED_GALLERIES.items():
        gallery = background.field(key)
        assert gallery is not None, f"clusterBackground has no {key!r} field"
        assert gallery.type is FieldType.IMAGE_LIST, (
            f"{key} is {gallery.type.value}; max_items is inert on anything but a multi field, so "
            "the declaration would be published and enforce nothing"
        )
        assert gallery.max_items == cap, (
            f"{key} declares max_items={gallery.max_items}, not the owner's {cap}"
        )

        ids = [f"cm{n:023d}" for n in range(cap + 1)]

        stored, error = coerce_value(gallery, ids[:cap])
        assert error is None, f"the {cap}th photograph was refused: {error}"
        assert stored == ids[:cap], (
            f"the ceiling is inclusive — a cap of {cap} that refuses the {cap}th is an off-by-one "
            "the designer meets as a lost photograph"
        )

        stored, error = coerce_value(gallery, ids)
        assert error == f"{gallery.label} may hold at most {cap} entries", error
        assert stored is None, (
            f"{key} stored {len(stored or [])} of {len(ids)} entries: a silent truncation, which "
            "is the failure this cap must not become"
        )

    for key, cap in CAPPED_GALLERIES.items():
        published = field_to_dict(background.field(key), "clusterBackground")
        assert published["maxItems"] == cap, published


def _stage(number: int):
    return next(s for s in STAGES if s.number == number)


def _media_ids(n: int) -> list[str]:
    return [f"cm{i:023d}" for i in range(n)]


def test_the_submit_gate_refuses_a_workshop_whose_gallery_is_one_short():
    spec = _stage(4)
    answered = {
        f.key: "Recorded."
        for e in spec.entities for f in e.fields if f.required
    }
    complete = dict(answered, **{key: _media_ids(25) for key in FLOORED_GALLERIES})
    assert stage_completeness(spec, complete, {}).is_complete, (
        "stage 4 is not complete with every required field answered and both galleries full — "
        f"outstanding: {stage_completeness(spec, complete, {}).missing}"
    )

    for key in FLOORED_GALLERIES:
        one_short = dict(complete, **{key: _media_ids(24)})
        score = stage_completeness(spec, one_short, {})
        assert not score.is_complete, (
            f"{key} holding 24 of 25 left stage 4 complete; the workshop could be submitted with "
            "a gallery the owner required 25 photographs in"
        )
        assert score.percent < 100, score.percent


def test_date_requires_iso_8601():
    spec = _f(type=FieldType.DATE)
    assert coerce_value(spec, "2026-02-10") == ("2026-02-10", None)
    assert coerce_value(spec, "10/02/2026")[1] is not None


def test_geo_bounds_are_checked():
    spec = _f(type=FieldType.GEO)
    value, error = coerce_value(spec, {"lat": 21.33, "lon": 83.61, "accuracy": 8})
    assert error is None and value["lat"] == pytest.approx(21.33)
    assert coerce_value(spec, {"lat": 200, "lon": 0})[1] is not None


def test_a_nan_coordinate_is_refused_by_the_range_test_it_falls_through():
    assert coerce_value(_f(type=FieldType.GEO), {"lat": "NaN", "lon": 83.61})[1] is not None


def test_a_lone_surrogate_is_dropped_rather_than_failing_the_whole_stage():
    value, error = coerce_value(_f(type=FieldType.TEXT), "Bandha \ud83d weave")
    assert error is None
    assert value == "Bandha  weave"
    value.encode("utf-8")


def test_a_control_character_cannot_reach_a_text_column():
    value, error = coerce_value(_f(type=FieldType.TEXT), "Bar\x00pali")
    assert (value, error) == ("Barpali", None)


def test_max_length_is_enforced():
    assert coerce_value(_f(max_length=5), "far too long")[1] is not None


def _entity(key: str):
    return next(e for _s, e in all_entities() if e.key == key)


def test_unknown_keys_are_dropped_not_rejected():
    entity = _entity("workshopSetup")
    clean, errors = validate_entry(entity, {"workshopTitle": "W", "somethingNew": "x"},
                                   enforce_required=False)
    assert "somethingNew" not in clean
    assert errors == {}


def test_required_is_only_enforced_on_submit():
    entity = _entity("workshopSetup")
    _clean, drafting = validate_entry(entity, {"workshopTitle": "W"}, enforce_required=False)
    assert drafting == {}
    _clean, submitting = validate_entry(entity, {"workshopTitle": "W"}, enforce_required=True)
    assert "craftName" in submitting


def test_one_bad_field_does_not_lose_the_others():
    entity = _entity("existingProduct")
    clean, errors = validate_entry(
        entity, {"name": "Saree", "price": "not a number"}, enforce_required=False
    )
    assert clean["name"] == "Saree"
    assert "price" in errors


VECTOR_TABLE = (
    pathlib.Path(__file__).resolve().parents[2] / "shared" / "text-format-vectors.json"
)

def _valid_aadhaar() -> str:
    from app.services.artisan_identity import verhoeff_ok

    for last in "0123456789":
        candidate = f"23456789012{last}"
        if verhoeff_ok(candidate):
            return candidate
    raise AssertionError("no Verhoeff-valid Aadhaar in the candidate range")


def _participant_field(key: str) -> FieldSpec:
    field = _entity("participant").field(key)
    assert field is not None, f"participant has no {key!r} field"
    return field


def test_a_typed_string_that_is_not_an_aadhaar_is_refused_rather_than_masked():
    aadhaar = _participant_field("aadhaarNumber")
    assert aadhaar.text_format is TextFormat.AADHAAR

    stored, error = coerce_value(aadhaar, "hello world 1234")
    assert error == "Aadhaar number must be 12 digits — remove any letters or symbols.", error
    assert stored is None, (
        f"{stored!r} was stored: a typo in the shape of an Aadhaar number, which is the whole of "
        "the defect. The format check has to run BEFORE store_masked"
    )

    real = _valid_aadhaar()
    assert coerce_value(aadhaar, real) == (f"XXXX XXXX {real[-4:]}", None)


def test_a_hydrated_mask_survives_re_coercion_without_a_refusal():
    aadhaar = _participant_field("aadhaarNumber")
    for mask in ("XXXX XXXX 0124", "XXXX XXXX XXXX"):
        stored, error = coerce_value(aadhaar, mask)
        assert error is None, f"{mask!r} was refused: {error}"
        assert stored == mask, f"{mask!r} came back as {stored!r}"


def test_store_masked_requires_an_aadhaar_format():
    aadhaar = _participant_field("aadhaarNumber")
    assert aadhaar.store_masked and aadhaar.text_format is TextFormat.AADHAAR

    with _swapped_attrs(aadhaar, text_format=TextFormat.NONE):
        problems = validate_registry()
        assert any("store_masked without text_format=AADHAAR" in p for p in problems), problems

    assert validate_registry() == []


def test_participant_email_is_bounded():
    email = _participant_field("email")
    assert email.type is FieldType.EMAIL
    assert email.text_format is TextFormat.EMAIL
    assert email.max_length == 254, "the longest an RFC-conformant address can be"

    long_but_well_formed = "a" * 250 + "@example.org"
    stored, error = coerce_value(email, long_but_well_formed)
    assert stored is None and error is not None
    assert "longer than 254" in error, error


def test_the_three_implementations_agree_on_the_shared_vector_table():
    payload = json.loads(VECTOR_TABLE.read_text(encoding="utf-8"))
    vectors = payload["vectors"]
    assert len(vectors) > 30, "the shared case table is suspiciously small"

    declared = {
        f.text_format.value
        for _s, e in all_entities()
        for f in e.fields
        if f.text_format is not TextFormat.NONE and not f.deprecated
    }
    covered = {row["format"] for row in vectors}
    assert declared <= covered, f"{declared - covered} is declared and has no vectors"

    for row in vectors + payload["server_only"]:
        spec = _f(label="Value", type=FieldType.TEXT,
                  text_format=TextFormat(row["format"]))
        _stored, error = coerce_value(spec, row["value"])
        assert error == row["error"], (
            f"{row['format']} {row['value']!r}: expected {row['error']!r}, got {error!r}"
        )


def test_the_stage_three_designer_boxes_refuse_what_the_designer_page_refuses():
    from app.services.address import normalize_pincode, pincode_error
    from app.services.contact_formats import email_error, normalize_email, phone_error

    plan = _entity("workshopPlan")

    checks = (
        ("designerPhone", phone_error,
         ("+91 9876500001", "9876500001", "+91 987650000", "+44 20 7946 0958",
          "abc9876500001def", "not a number")),
        ("designerEmail", lambda v: email_error(normalize_email(v)),
         ("latha.nayak@nift.ac.in", "latha", "latha@example", "@example.org",
          "latha@example.org, ammaji@example.org")),
        ("designerPincode", lambda v: pincode_error(normalize_pincode(v) or v),
         ("768029", "768 029", "76802", "068029", "7680A9", "---")),
    )

    for key, validator, values in checks:
        field = plan.field(key)
        verdicts = {validator(value) is None for value in values}
        assert verdicts == {True, False}, (
            f"{key}'s cases are all-accept or all-refuse, so half of this test is vacuous"
        )
        for value in values:
            stored, error = coerce_value(field, value)
            expected = validator(value)
            assert error == expected, (
                f"{key} {value!r}: the stage box answers {error!r} and the Designer Page's own "
                f"validator answers {expected!r}. Two answers for one rule is the state this "
                "feature was written to end."
            )
            if expected is None:
                assert stored == value, (
                    f"{key} {value!r} was accepted and stored as {stored!r}; an accepted value must "
                    "be kept as typed, not reformatted under the designer"
                )
            else:
                assert stored is None, (
                    f"{key} {value!r} was refused with {error!r} and still stored {stored!r} — a "
                    "malformed value in a ministry document behind an error nobody blocked on"
                )
