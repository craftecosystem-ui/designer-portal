import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.stage_schema import STAGES, validate_entry


def _spec(entity_key: str, field_key: str):
    for stage in STAGES:
        for entity in stage.entities:
            if entity.key == entity_key:
                return entity, entity.field(field_key)
    raise AssertionError(f"{entity_key}.{field_key} is not in the registry")


def test_saving_a_blank_derivable_field_stores_the_computed_value():
    entity, _ = _spec("workshopSetup", "durationDays")
    cleaned, errors = validate_entry(entity, {
        "workshopTitle": "Design & Prototype Development Workshop",
        "schemeName": "NHDP",
        "craftName": "Sambalpuri Bandha",
        "clusterName": "Barpali",
        "state": "Odisha",
        "district": "Bargarh",
        "startDate": "2026-01-12",
        "endDate": "2026-02-10",
    }, enforce_required=False)

    assert not errors, errors
    assert cleaned["durationDays"] == 30


def test_a_value_the_designer_typed_is_never_overwritten_by_the_derivation():
    entity, _ = _spec("workshopSetup", "durationDays")
    cleaned, _errors = validate_entry(entity, {
        "workshopTitle": "W",
        "startDate": "2026-01-12",
        "endDate": "2026-02-10",
        "durationDays": 24,
    }, enforce_required=False)

    assert cleaned["durationDays"] == 24


def test_the_stage_that_could_not_be_submitted_can_now_be_submitted():
    entity, _ = _spec("costSheet", "totalCost")
    cleaned, errors = validate_entry(entity, {
        "productRef": "prod-1",
        "materialCost": "1650.00",
        "labourCost": "3150.00",
        "expectedPrice": "6500.00",
    }, enforce_required=True)

    assert errors == {}, errors
    assert cleaned["totalCost"] == "4800.00"
