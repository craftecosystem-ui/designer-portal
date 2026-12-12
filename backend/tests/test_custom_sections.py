import json

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.custom_sections import (
    CUSTOM_ENTITY_KEY,
    V1_FIELD_TYPES,
    CustomDefinition,
    CustomFieldSpec,
    CustomOption,
    CustomSectionEditError,
    CustomSectionSpec,
    plan_custom_write,
    plan_definition,
    validate_custom_entry,
    validate_definition,
)
from app.services.report_custom_sections import (
    RETIRED_NOTE,
    CustomReportField,
    CustomSectionItem,
    custom_section_blocks_standalone,
)
from app.services.report_model import HeadingBlock, KeyValueBlock
from app.services.report_templates import (
    apply_report_settings,
    template as get_template,
)
from app.services.stage_schema import (
    Cardinality,
    FieldType,
    Tier,
    stage,
    stage_completeness,
    stages,
)

STAGE = "WORKSHOP_SETUP"
def _field(key="looms", label="How many looms?", **kw) -> CustomFieldSpec:
    kw.setdefault("type", FieldType.INT)
    return CustomFieldSpec(key=key, label=label, **kw)


def _section(*fields: CustomFieldSpec, key="extra", stage_key=STAGE, **kw) -> CustomSectionSpec:
    return CustomSectionSpec(
        key=key, title=kw.pop("title", "Loom shed"), stage_key=stage_key,
        fields=tuple(fields), **kw
    )


def test_the_reserved_key_cannot_be_a_registry_entity_or_a_designers_own():
    assert CUSTOM_ENTITY_KEY.startswith("_")
    assert all(
        e.key != CUSTOM_ENTITY_KEY for s in stages() for e in s.entities
    )
    problems = validate_definition([_section(_field(key=CUSTOM_ENTITY_KEY))])
    assert any(CUSTOM_ENTITY_KEY in p for p in problems)


def test_the_collection_sweep_can_never_reach_the_custom_row():
    for spec in stages():
        collection_keys = {
            e.key for e in spec.entities if e.cardinality is Cardinality.COLLECTION
        }
        assert CUSTOM_ENTITY_KEY not in collection_keys


def test_the_reserved_container_cannot_be_named_as_an_emptied_collection():
    from app.schemas.design_workshops import StageSaveIn

    with pytest.raises(ValueError, match="underscore"):
        StageSaveIn(emptiedEntities=[CUSTOM_ENTITY_KEY])
    assert StageSaveIn(emptiedEntities=["costSheet"]).emptiedEntities == ["costSheet"]


def test_promoted_columns_cannot_be_written_from_a_custom_field():
    from app.services.stage_schema import PROMOTED_COLUMNS, promoted_values

    assert all(not path.startswith(CUSTOM_ENTITY_KEY) for path in PROMOTED_COLUMNS)
    assert promoted_values(CUSTOM_ENTITY_KEY, {"craftName": "Ikat", "title": "x"}) == {}


def test_a_required_field_must_be_basic_tier():
    problems = validate_definition(
        [_section(_field(required=True, tier=Tier.STANDARD))]
    )
    assert any("Only a Basic field may be required" in p or "only a BASIC" in p.lower()
               for p in problems)
    assert validate_definition([_section(_field(required=True, tier=Tier.BASIC))]) == []


def test_a_key_that_collides_with_a_core_field_of_that_stage_is_refused_by_name():
    problems = validate_definition([_section(_field(key="craftName", label="Loom count"))])
    assert any("craftName" in p and "Craft" in p for p in problems)


def test_two_custom_fields_on_one_stage_may_not_share_a_label():
    problems = validate_definition([
        _section(_field(key="a", label="Loom count"), key="one"),
        _section(_field(key="b", label="Loom count"), key="two"),
    ])
    assert any("Loom count" in p for p in problems)


def test_two_fields_may_not_share_a_key_even_in_different_sections():
    problems = validate_definition([
        _section(_field(key="looms"), key="one"),
        _section(_field(key="looms", label="Loom count"), key="two"),
    ])
    assert any("looms" in p for p in problems)


def test_a_section_must_name_a_real_stage():
    assert any("FOO" in p for p in validate_definition([_section(_field(), stage_key="FOO")]))
    assert any(
        "stages" in p for p in validate_definition([_section(_field(), stage_key="")])
    )


@pytest.mark.parametrize(
    "excluded",
    [
        FieldType.IMAGE,
        FieldType.VIDEO,
        FieldType.GEO,
    ],
)
def test_media_rich_text_references_and_coordinates_are_refused_in_v1(excluded):
    assert excluded not in V1_FIELD_TYPES
    problems = validate_definition([_section(_field(type=excluded))])
    assert any(excluded.value in p for p in problems)


def test_a_choice_needs_at_least_two_options_and_a_non_choice_needs_none():
    one = _field(key="dye", type=FieldType.ENUM, options=(CustomOption("NATURAL"),))
    assert any("at least two" in p for p in validate_definition([_section(one)]))
    stray = _field(key="dye", type=FieldType.TEXT, options=(CustomOption("A"), CustomOption("B")))
    assert any("cannot carry options" in p for p in validate_definition([_section(stray)]))


def test_a_bound_that_would_never_be_checked_is_refused_rather_than_stored():
    problems = validate_definition(
        [_section(_field(key="notes", label="Notes", type=FieldType.TEXT, min_value=1))]
    )
    assert any("never be checked" in p for p in problems)


def test_a_bad_value_is_a_per_field_message_and_the_other_fields_still_save():
    fields = [_field(), _field(key="shed", label="Shed", type=FieldType.TEXT)]
    result = validate_custom_entry(fields, {"looms": "twelve", "shed": "Tiled"})
    assert set(result.errors) == {"looms"}
    assert "How many looms?" in result.errors["looms"]
    assert result.clean == {"shed": "Tiled"}


def test_a_retired_fields_stored_answer_round_trips_instead_of_being_dropped():
    retired = _field(key="oldLooms", label="How many looms?", retired=True)
    result = validate_custom_entry([retired], {"oldLooms": 12})
    assert result.clean == {"oldLooms": 12}
    assert result.dropped == ()


def test_a_retired_required_field_never_blocks_a_submission():
    retired = _field(required=True, tier=Tier.BASIC, retired=True)
    assert validate_custom_entry([retired], {}, enforce_required=True).errors == {}


def test_a_client_one_release_behind_writes_no_custom_row_at_all():
    write = plan_custom_write([_field()], sent=None, previous={"looms": 12})
    assert write.data is None
    assert write.errors == {}
    assert write.dropped == ()


def test_a_never_read_client_merges_the_custom_row_instead_of_replacing_it():
    fields = [_field(), _field(key="shed", label="Shed", type=FieldType.TEXT)]
    write = plan_custom_write(
        fields, sent={"shed": "Tiled"}, previous={"looms": 12}, merge=True
    )
    assert write.data == {"looms": 12, "shed": "Tiled"}


def test_a_client_that_has_read_the_row_still_deletes_by_omission():
    write = plan_custom_write([_field()], sent={}, previous={"looms": 12}, merge=False)
    assert write.data == {}


def test_a_rejected_value_does_not_destroy_the_answer_already_stored_under_it():
    price = _field(key="price", label="Price", type=FieldType.MONEY)
    write = plan_custom_write([price], sent={"price": "65OO"}, previous={"price": "6500.00"})
    assert write.data == {"price": "6500.00"}
    assert "price" in write.errors


def test_the_submit_gate_reads_the_row_as_it_will_stand_and_not_the_payload():
    field = _field(required=True, tier=Tier.BASIC)
    assert "looms" in plan_custom_write([field], sent=None, previous={}, submit=True).errors
    assert plan_custom_write([field], sent=None, previous={"looms": 12}, submit=True).errors == {}
    assert plan_custom_write([field], sent={"looms": 12}, previous={}, submit=True).errors == {}
    assert plan_custom_write([field], sent={}, previous={}, submit=False).errors == {}


def test_a_retired_sections_answers_survive_the_next_ordinary_save():
    definition = CustomDefinition(sections=(
        CustomSectionSpec(key="extra", title="Loom shed", stage_key=STAGE, retired=True,
                          fields=(_field(id="f1"),)),
    ))
    specs = definition.fields_for(STAGE)
    assert [f.key for f in specs] == ["looms"]
    assert all(f.retired for f in specs)
    write = plan_custom_write(specs, sent={"looms": 12}, previous={"looms": 12})
    assert write.data == {"looms": 12}
    assert write.dropped == ()
    write = plan_custom_write(specs, sent={}, previous={"looms": 12})
    assert write.data == {"looms": 12}
    assert write.dropped == ()
    superseded = CustomDefinition(sections=(CustomSectionSpec(
        key="extra", title="Loom shed", stage_key=STAGE, id="sec1",
        fields=(
            _field(id="f1", retired=True, superseded_by="f2"),
            _field(id="f2", key="loomsR2", label="How many weavers?"),
        ),
    ),))
    write = plan_custom_write(
        superseded.fields_for(STAGE), sent={"loomsR2": 14}, previous={"looms": 12}
    )
    assert write.data == {"looms": 12, "loomsR2": 14}
    assert write.dropped == ()
    assert write.errors == {}
    live_only = plan_custom_write([_field()], sent={}, previous={"looms": 12})
    assert live_only.data == {}
    required = CustomSectionSpec(
        key="extra", title="Loom shed", stage_key=STAGE, retired=True,
        fields=(_field(id="f1", required=True, tier=Tier.BASIC),),
    )
    scored = _score(CustomDefinition(sections=(required,)).fields_for(STAGE), {})
    assert scored.required_total == stage_completeness(stage(STAGE), {}, {}).required_total


def test_a_definition_edit_that_narrows_a_bound_cannot_make_a_stage_unsubmittable():
    narrowed = _field(max_value=100, required=True, tier=Tier.BASIC)
    write = plan_custom_write([narrowed], sent=None, previous={"looms": 500}, submit=True)
    assert write.errors == {}
    assert "How many looms?" not in _score([narrowed], {"looms": 500}).missing
    dye = _field(key="dye", label="Dye", type=FieldType.ENUM,
                 options=(CustomOption("NATURAL", "Natural"), CustomOption("MIXED", "Mixed")))
    assert plan_custom_write(
        [dye], sent=None, previous={"dye": "CHEMICAL"}, submit=True
    ).errors == {}


def _score(fields, values, stage_key=STAGE):
    return stage_completeness(
        stage(stage_key), {}, {}, custom_fields=fields, custom_values=values
    )


def _stored(*fields: CustomFieldSpec, key="extra", section_id="sec1") -> CustomSectionSpec:
    return CustomSectionSpec(
        key=key, title="Loom shed", stage_key=STAGE, id=section_id, fields=tuple(fields)
    )


def test_rewriting_the_label_of_an_answered_field_supersedes_it():
    stored = [_stored(_field(id="f1"))]
    incoming = [_stored(_field(id="f1", label="How many weavers?"))]
    plan = plan_definition(stored, incoming, {STAGE: {"looms"}})
    (field_plan,) = plan.sections[0].fields
    assert field_plan.action == "SUPERSEDE"
    assert field_plan.supersedes_id == "f1"
    assert field_plan.spec.key != "looms"
    assert field_plan.spec.label == "How many weavers?"
    assert plan.superseded == 1
    assert plan.sections[0].bumps_revision is True


def test_deleting_an_answered_field_retires_it_and_can_never_delete_it():
    plan = plan_definition([_stored(_field(id="f1"))], [_stored()], {STAGE: {"looms"}})
    (field_plan,) = plan.sections[0].fields
    assert field_plan.action == "RETIRE"
    assert all(
        f.action != "DELETE" for s in plan.sections for f in s.fields
    )


def test_a_section_whose_fields_were_answered_is_retired_rather_than_removed():
    plan = plan_definition([_stored(_field(id="f1"))], [], {STAGE: {"looms"}})
    assert [s.action for s in plan.sections] == ["RETIRE"]
    assert plan.retired >= 1


def test_a_stale_client_re_sending_the_old_key_does_not_supersede_the_question_twice():
    stored = [_stored(
        _field(id="f1", retired=True, superseded_by="f2"),
        _field(id="f2", key="loomsR2", label="How many weavers?"),
    )]
    incoming = [_stored(_field(id="", label="How many weavers?"))]
    plan = plan_definition(stored, incoming, {STAGE: {"looms"}})
    actions = [f.action for f in plan.sections[0].fields]
    assert "SUPERSEDE" not in actions
    assert plan.superseded == 0


def test_a_key_retired_by_deletion_cannot_be_claimed_again():
    stored = [_stored(_field(id="f1", retired=True))]
    with pytest.raises(CustomSectionEditError) as exc:
        plan_definition(stored, [_stored(_field(id="", label="Something else"))],
                        {STAGE: {"looms"}})
    assert "looms" in str(exc.value)


def test_an_answered_section_cannot_be_moved_to_another_stage():
    stored = [_stored(_field(id="f1"))]
    moved = [CustomSectionSpec(key="extra", title="Loom shed", stage_key="DESIGN_BRIEF",
                               id="sec1", fields=(_field(id="f1"),))]
    with pytest.raises(CustomSectionEditError) as exc:
        plan_definition(stored, moved, {STAGE: {"looms"}})
    assert "stage" in str(exc.value)
    assert plan_definition(stored, moved, {}).sections[0].action == "EDIT"


def test_a_key_that_holds_an_answer_cannot_be_claimed_by_a_new_section():
    stored = [_stored(_field(id="f1"), key="extra")]
    fresh = [CustomSectionSpec(
        key="survey", title="Shed survey", stage_key=STAGE,
        fields=(_field(key="looms", label="How many weavers?"),),
    )]
    with pytest.raises(CustomSectionEditError) as exc:
        plan_definition(stored, fresh, {STAGE: {"looms"}})
    assert "looms" in str(exc.value)
    assert plan_definition(stored, fresh, {}).sections


def test_two_specs_can_never_reach_the_answer_path_under_one_container_key():
    definition = CustomDefinition(sections=(
        CustomSectionSpec(key="extra", title="Loom shed", stage_key=STAGE, id="sec1", retired=True,
                          fields=(_field(id="f2", retired=True),)),
        CustomSectionSpec(key="survey", title="Shed survey", stage_key=STAGE, id="sec2",
                          fields=(_field(id="f3", label="How many looms are in the shed?",
                                         type=FieldType.TEXT),)),
    ))
    specs = definition.fields_for(STAGE)
    assert [f.key for f in specs] == ["looms"]
    assert [f.label for f in specs] == ["How many looms are in the shed?"]
    assert [f.retired for f in specs] == [False]
    write = plan_custom_write(specs, sent={"looms": "about nine"}, previous={"looms": 12})
    assert write.errors == {}
    assert write.data == {"looms": "about nine"}
    assert write.dropped == ()


def _item(**kw) -> CustomSectionItem:
    kw.setdefault("key", "extra")
    kw.setdefault("title", "Loom shed")
    kw.setdefault("stage_key", STAGE)
    return CustomSectionItem(**kw)


def test_an_answered_custom_field_reaches_the_document_under_its_own_label():
    blocks = custom_section_blocks_standalone(_item(
        fields=(CustomReportField(key="looms", label="How many looms?", type="INT"),),
        values={"looms": 12},
    ))
    assert any(isinstance(b, HeadingBlock) for b in blocks)
    grid = next(b for b in blocks if isinstance(b, KeyValueBlock))
    assert grid.pairs[0][0] == "How many looms?"
    assert "12" in grid.pairs[0][1][0].text


def test_an_answer_given_under_a_superseded_wording_prints_with_the_wording_it_was_given():
    blocks = custom_section_blocks_standalone(_item(
        fields=(
            CustomReportField(key="looms", label="How many looms?", type="INT", retired=True),
            CustomReportField(key="loomsR2", label="How many weavers?", type="INT"),
        ),
        values={"looms": 12, "loomsR2": 4},
    ))
    grid = next(b for b in blocks if isinstance(b, KeyValueBlock))
    labels = [label for label, _ in grid.pairs]
    assert f"How many looms? ({RETIRED_NOTE})" in labels
    assert "How many weavers?" in labels


def test_a_designers_question_survives_a_round_trip_and_reaches_a_built_report():
    from app.services.report_builder import WorkshopData, build_report
    from app.services.report_custom_sections import attach_custom_sections
    from app.services.report_model import ReportMeta

    definition = [_field(required=True, tier=Tier.BASIC), _field(
        key="dye", label="Dye used", type=FieldType.ENUM,
        options=(CustomOption("NATURAL", "Natural dye"), CustomOption("CHEMICAL", "Chemical dye")),
    )]
    written = plan_custom_write(
        definition, sent={"looms": "12", "dye": "NATURAL"}, previous={}, submit=True
    )
    assert written.errors == {}

    data = WorkshopData(workshop_id="w1", title="Ikat workshop")
    attach_custom_sections(data, [_item(
        fields=tuple(
            CustomReportField(key=f.key, label=f.label, type=f.type.value,
                              options=tuple((o.value, o.display) for o in f.options),
                              required=f.required)
            for f in definition
        ),
        values=written.data,
    )])

    base = get_template("DETAILED_TECHNICAL")
    shaped = apply_report_settings(base, None, custom_sections=[_section(*definition)])
    document, _warnings = build_report(
        data, "DETAILED_TECHNICAL", lambda _id: None,
        meta=ReportMeta(title="Ikat workshop"), template=shaped,
    )

    text = json.dumps([
        [run.text for run in getattr(block, "runs", ())]
        + [
            run.text
            for pair in getattr(block, "pairs", ())
            for run in pair[1]
        ]
        + [pair[0] for pair in getattr(block, "pairs", ())]
        for block in document.blocks
    ])
    assert "How many looms?" in text
    assert "12" in text
    assert "Natural dye" in text
    assert "NATURAL\"" not in text
