from __future__ import annotations

from typing import Any

import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.design_workshops import (
    _PRODUCT_TYPE_TO_CATEGORY,
    REFERENCE_MODELS,
    ReferencePhoto,
)
from app.services.report_builder import (
    ReferencedRecord,
    WorkshopData,
    build_report,
    format_value,
)
from app.services.report_model import (
    CoverBlock,
    ImageBlock,
    ImageGridBlock,
    ImageRef,
    KeyValueBlock,
    MetricRowBlock,
    ParagraphBlock,
    ReportMeta,
    TableBlock,
    runs_text,
)
from app.services.stage_schema import (
    ENUMS,
    REFERENCE_HYDRATION,
    Cardinality,
    EntitySpec,
    FieldSpec,
    FieldType,
    ReportRole,
    stages,
)

CARRIED: dict[str, dict[str, str]] = {}
for _path, _mapping in REFERENCE_HYDRATION.items():
    _entity_key, _, _ref_field = _path.partition(".")
    CARRIED.setdefault(_entity_key, {}).update({t: s for s, t in _mapping.items()})

_ENTITIES: dict[str, EntitySpec] = {e.key: e for s in stages() for e in s.entities}
_ENTITY_STAGE: dict[str, str] = {e.key: s.key for s in stages() for e in s.entities}


def _spec(entity_key: str, field_key: str) -> FieldSpec:
    field = _ENTITIES[entity_key].field(field_key)
    assert field is not None, (
        f"{entity_key}.{field_key} is a REFERENCE_HYDRATION target with no field to land on. "
        f"stage_schema.validate_registry refuses this; if you are reading it here the registry "
        f"check was skipped."
    )
    return field


def _hydration_pairs() -> list[tuple[str, str, str]]:
    return [(entity_key, target, source)
            for entity_key, fields in CARRIED.items()
            for target, source in fields.items()]


def test_a_carried_enum_can_only_receive_a_token_the_report_can_name():
    declared = set(ENUMS["PRODUCT_CATEGORY"])
    produced = {v for v in _PRODUCT_TYPE_TO_CATEGORY.values() if v}
    assert produced <= declared, (
        f"_PRODUCT_TYPE_TO_CATEGORY maps a ProductType onto {sorted(produced - declared)}, which "
        f"is not a PRODUCT_CATEGORY token. enum_label would print it verbatim into the report."
    )
    for entity_key, target, _source in _hydration_pairs():
        spec = _spec(entity_key, target)
        if spec.type in (FieldType.ENUM, FieldType.MULTI_ENUM):
            assert spec.enum in ENUMS, (
                f"{entity_key}.{target} is an ENUM field with no canonical option list, so every "
                f"value hydrated into it prints as its raw token."
            )


class _SourceRow:
    def __init__(self, **columns: Any) -> None:
        self.__dict__.update(columns)

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(
            f"REFERENCE_MODELS read the column {name!r}, which this fixture does not set. If you "
            f"have just widened a reference model, add {name!r} to the source row in "
            f"tests/test_report_carry_forward.py so the new value is actually asserted on."
        )


def _media(media_type: str, filename: str, purpose: str | None = None) -> _SourceRow:
    return _SourceRow(mediaType=media_type, originalFilename=filename, extraMetadata=purpose
                      and {"purpose": purpose})


_MEDIA_IMAGE = _media("IMAGE", "saree-on-the-loom.jpg")


def _source_rows() -> dict[str, _SourceRow]:
    return {
        "Artisan": _SourceRow(
            id="artisan-1",
            name="Bhikari Meher",
            localName="ଭିକାରୀ ମେହେର",
            gender="Male",
            phone="9876543210",
            phoneCountryCode="+91",
            email="bhikari.meher@example.in",
            place="Barpali",
            address="House 44, Weavers' Lane, Barpali",
            aadhaarNumber="234567890123",
            aadhaarLast4="0123",
            pehchanCardAvailable=True,
            pehchanCardNumber="APC7781234509",
            notes="Works to commission through the cooperative; prefers morning sittings.",
            dos="Address him as Guruji\nAllow time for the tying to be explained",
            donts="Do not photograph the loom shed without asking",
            recordedAt="2025-03-12T09:15:00+05:30",
            dateOfBirth="1971-01-08T00:00:00+05:30",
            craftStartDate="1994-01-15T00:00:00+05:30",
            experienceYears=31,
            craft=_SourceRow(name="Sambalpuri Ikat"),
            location=_SourceRow(
                village="Barpali", district="Bargarh", state="Odisha", pincode="768029",
                address="Weavers' Lane, Barpali", subjectLatitude=21.1857, subjectLongitude=83.5876,
            ),
            workshop=_SourceRow(title="Barpali cluster documentation, 2025"),
            media=(
                _MEDIA_IMAGE,
                _media("AUDIO", "introduction.m4a"),
            ),
            extraMetadata={"experienceYears": 27, "age": 54},
        ),
        "ProductDocumentation": _SourceRow(
            id="product-1",
            productName="Sambalpuri Ikat saree",
            localName="ସମ୍ବଲପୁରୀ ଶାଢ଼ୀ",
            productType="PACKAGING",
            craftName="Sambalpuri Ikat",
            place="Barpali",
            rawMaterialsUsed="Mulberry silk, natural indigo",
            mainToolsUsed="Pit loom, warping drum",
            sellingPrice="12500.00",
            costOfMaking="7400.00",
            marketDemand="HIGH",
            productFunctionUse="Worn at weddings and festivals",
            artisanName="Bhikari Meher",
            size="Six yards with a two-foot pallu",
            timeTakenToCompleteProduct="Eighteen days on the loom",
            remarks="Two colourways were documented; the indigo one is shown.",
            recordedAt="2025-03-12T10:40:00+05:30",
            lengthInches="18.00",
            breadthInches="12.00",
            heightInches="2.00",
            extraMetadata={
                "fieldProvenance": {
                    "lengthInches": {"by": "usr_3", "byName": "R. Menon",
                                     "at": "2025-03-12T10:40:00+05:30",
                                     "method": "VISION_MODEL", "methodProvider": "gemini"},
                    "breadthInches": {"by": "usr_3", "byName": "R. Menon",
                                      "at": "2025-03-12T10:40:00+05:30",
                                      "method": "VISION_MODEL", "methodProvider": "gemini"},
                    "heightInches": {"by": "usr_3", "byName": "R. Menon",
                                     "at": "2025-03-12T10:40:00+05:30", "method": "TYPED"},
                },
            },
            location=_SourceRow(
                village="Barpali", district="Bargarh", state="Odisha", pincode="768029",
                subjectLatitude=21.1857, subjectLongitude=83.5876,
            ),
            media=(_MEDIA_IMAGE, _media("VIDEO", "cutting-down-the-saree.mp4")),
        ),
        "ToolDocumentation": _SourceRow(
            id="tool-1",
            toolkitName="Pit loom",
            localName="ଗାଡ଼ ତନ୍ତ",
            englishName="Throw-shuttle pit loom",
            craftName="Sambalpuri Ikat",
            place="Barpali",
            artisanId="artisan-1",
            artisanName="Bhikari Meher",
            material="Sal wood and bamboo",
            processUsedIn="Weaving the tie-dyed warp and weft",
            replacementCost="18500.00",
            yearsInUse=22,
            maker="LOCAL_BLACKSMITH",
            traditionType="TRADITIONAL",
            suggestionsForToolImprovement="A wider reed would let the pallu be woven in one pass.",
            remarks="Rebuilt once after the 2019 flood.",
            recordedAt="2025-03-13T08:05:00+05:30",
            lengthInches="96.00",
            breadthInches="48.00",
            heightInches="30.00",
            height="150.00",
            width="120.00",
            thickness="6.50",
            weight="88.00",
            radius="14.00",
            extraMetadata={
                "fieldProvenance": {
                    "lengthInches": {"by": "usr_4", "byName": "S. Bal",
                                     "at": "2025-03-13T08:05:00+05:30",
                                     "method": "PHOTO_GEOMETRY", "methodTechnique": "SCALE"},
                    "breadthInches": {"by": "usr_4", "byName": "S. Bal",
                                      "at": "2025-03-13T08:05:00+05:30",
                                      "method": "PHOTO_GEOMETRY", "methodTechnique": "SCALE"},
                    "heightInches": {"by": "usr_4", "byName": "S. Bal",
                                     "at": "2025-03-13T08:05:00+05:30",
                                     "method": "PHOTO_GEOMETRY", "methodTechnique": "SCALE"},
                },
            },
            location=_SourceRow(
                village="Barpali", district="Bargarh", state="Odisha", pincode="768029",
                subjectLatitude=21.1857, subjectLongitude=83.5876,
            ),
            media=(
                _media("IMAGE", "STAGE_STEP_1_warping.jpg"),
                _media("IMAGE", "STAGE_STEP_2_treadles.jpg"),
                _media("AUDIO", "weaver-explains.m4a"),
                _media("IMAGE", "grid-length.jpg", purpose="MEASUREMENT_GRID"),
            ),
            artisanLinks=(
                _SourceRow(artisanId="artisan-2", artisan=_SourceRow(id="artisan-2", name="Sanjukta Meher")),
                _SourceRow(artisanId="artisan-1", artisan=_SourceRow(id="artisan-1", name="Bhikari Meher")),
            ),
        ),
        "Process": _SourceRow(
            id="process-1",
            name="Bandha tie-and-dye",
            notes="The warp is tied in bundles and dipped, darkest colour last.",
            preProcessAvailable=True,
            recordedAt="2025-03-14T11:00:00+05:30",
            product=_SourceRow(productName="Sambalpuri Ikat saree"),
            media=(_media("VIDEO", "pre-process.mp4"),),
            steps=(
                _SourceRow(sortOrder=1, name="Degumming the silk", stepType="STEP",
                           notes="Boiled with soda ash.", media=(_MEDIA_IMAGE,)),
                _SourceRow(sortOrder=2, name="Tying the bundles", stepType="STEP", notes="",
                           media=()),
                _SourceRow(sortOrder=3, name="Dyeing", stepType="GROUP",
                           notes="Lightest colour first.", media=()),
            ),
        ),
        "Craft": _SourceRow(
            id="craft-1",
            name="Sambalpuri Ikat",
            localName="ସମ୍ବଲପୁରୀ ବନ୍ଧା",
            category="Weaving",
            place="Barpali",
            description="Warp and weft are tied and dyed before the cloth is woven.",
            recordedAt="2024-11-05T10:00:00+05:30",
            workshop=_SourceRow(title="Barpali cluster documentation, 2024"),
            media=(_MEDIA_IMAGE, _media("PDF", "gazetteer-page.pdf")),
        ),
        "Questionnaire": _SourceRow(
            id="questionnaire-1",
            title="Barpali cluster intake survey",
        ),
        "QuestionnaireInterview": _SourceRow(
            id="interview-1",
            title="Barpali weavers, group 2",
            interviewDate="2026-03-14T09:30:00+05:30",
            place="Barpali",
            language="Odia",
            recordedAt="2026-03-15T18:20:00+05:30",
            workshop=_SourceRow(title="Barpali cluster documentation, 2024"),
            artisans=tuple(_SourceRow() for _ in range(6)),
            responses=(
                _SourceRow(questionId="q-1", answerText="Six looms in the house, four working.",
                           updatedAt="2026-03-14T10:05:00+05:30",
                           question=_SourceRow(id="q-1", sectionCode="AHOUSEHOLD")),
                _SourceRow(questionId="q-2", answerText="Two sons weave; the elder also dyes.",
                           updatedAt="2026-03-14T10:20:00+05:30",
                           question=_SourceRow(id="q-2", sectionCode="AHOUSEHOLD")),
                _SourceRow(questionId="q-3", answerText="Sold through the cooperative at Barpali.",
                           updatedAt="2026-03-14T11:40:00+05:30",
                           question=_SourceRow(id="q-3", sectionCode="CMARKET")),
                _SourceRow(questionId="q-4", answerText="   ",
                           updatedAt="2026-03-16T09:00:00+05:30",
                           question=_SourceRow(id="q-4", sectionCode="DTRAINING")),
            ),
            media=(
                _MEDIA_IMAGE,
                _media("AUDIO", "BLIVELIHOOD_Q14_GROUP2_001432_140320260930.m4a"),
                _SourceRow(mediaType="IMAGE", originalFilename="consent-sheet.jpg",
                           extraMetadata={"sectionCode": "DTRAINING"}),
            ),
        ),
    }


PHOTO_ID = "media-photo-1"
PHOTO_CAPTION = "The saree on the loom, three days before it was cut down."


_INTERNAL_SOURCE_ROWS: dict[str, dict[str, Any]] = {
    "DwPrototype": {
        "name": "Ikat table runner, wide border",
        "materials": ["Cotton", "Natural indigo"],
        "lengthCm": 180.0,
        "widthCm": 45.0,
        "heightCm": 2.0,
        "weightG": 640.0,
        "dimensionsNote": "180 x 45, fringe 6 cm either end",
        "makingTimeDays": 4.5,
        "processSummary": "Warped on the pit loom; four tie-and-dye bands across the width.",
    },
}


def _internal_source_models() -> dict[str, set[str]]:
    wanted: dict[str, set[str]] = {}
    models = {e.name for e in _ENTITIES.values()}
    for path, mapping in REFERENCE_HYDRATION.items():
        entity_key, _, ref_field = path.partition(".")
        model = _spec(entity_key, ref_field).ref_model
        if model in models:
            wanted.setdefault(model, set()).update(mapping)
    return wanted


def _reference_data() -> dict[str, dict[str, Any]]:
    rows = _source_rows()
    photo = ReferencePhoto(id=PHOTO_ID, caption=PHOTO_CAPTION)
    produced: dict[str, dict[str, Any]] = {
        model: REFERENCE_MODELS[model].data(rows[model], photo)
        for model in rows
    }
    for model, keys in _internal_source_models().items():
        fixture = _INTERNAL_SOURCE_ROWS.get(model)
        assert fixture is not None, (
            f"{model} is now an internal hydration source and this file has no fixture row for it. "
            f"Add one to _INTERNAL_SOURCE_ROWS holding every key the mapping reads, or the carry "
            f"will be asserted against an empty record and pass while printing nothing."
        )
        missing = sorted(keys - set(fixture))
        assert not missing, (
            f"_INTERNAL_SOURCE_ROWS[{model!r}] is missing {missing}, which some mapping reads. A "
            f"blank source is indistinguishable here from a carry that does not work."
        )
        produced[model] = dict(fixture)
    return produced


def _hydrated_rows() -> dict[str, dict[str, Any]]:
    produced = _reference_data()
    ref_field_model = {
        f"{e.key}.{f.key}": f.ref_model
        for e in _ENTITIES.values() for f in e.fields if f.type is FieldType.REF
    }
    out: dict[str, dict[str, Any]] = {}
    for path, mapping in REFERENCE_HYDRATION.items():
        entity_key, _, ref_field = path.partition(".")
        source = produced[ref_field_model[path]]
        row = out.setdefault(entity_key, {})
        row[ref_field] = f"{ref_field_model[path]}-ref"
        for source_key, target_key in mapping.items():
            value = source.get(source_key)
            if value in (None, ""):
                continue
            spec = _spec(entity_key, target_key)
            row[target_key] = (
                [value] if spec.type.is_multi and not isinstance(value, list) else value
            )
    return out


def _workshop_data() -> WorkshopData:
    rows = _hydrated_rows()
    data = WorkshopData(workshop_id="dw-1", title="Design & Prototype Workshop — Sambalpuri Ikat")
    for entity_key, row in rows.items():
        stage_key = _ENTITY_STAGE[entity_key]
        entity = _ENTITIES[entity_key]
        row = dict(row, _entryId=f"entry-{entity_key}")
        if entity.cardinality is Cardinality.SINGLETON:
            data.singletons.setdefault(stage_key, {}).update(row)
        else:
            data.collections.setdefault(stage_key, {}).setdefault(entity_key, []).append(row)
    data.collections["PROTOTYPE_DEVELOPMENT"]["prototype"][0].update(
        prototypeCode="PT-01", name="Ikat table runner", materials=["Cotton"],
    )
    data.collections["FINAL_PROTOTYPE_DOCUMENTATION"]["finalProduct"][0].setdefault(
        "productCode", "FP-01"
    )
    data.collections["PROTOTYPE_VALIDATION"]["prototypeValidation"][0].setdefault(
        "decision", "APPROVED"
    )
    data.collections["TRADITIONAL_PROCESS_BASELINE"]["processStep"][0]["stepNumber"] = 1
    for model in ("Artisan", "ProductDocumentation", "ToolDocumentation", "Process", "Craft"):
        data.references[f"{model}-ref"] = ReferencedRecord(
            model=model, label=f"{model} record", photo=PHOTO_ID,
            place="Barpali", district="Bargarh", state="Odisha",
        )
    return data


def _resolver(media_id: str) -> ImageRef:
    return ImageRef(source=media_id, width_px=1200, height_px=900, mime_type="image/jpeg")


def _document_text(document: Any) -> str:
    parts: list[str] = []
    for block in document.blocks:
        if isinstance(block, ParagraphBlock):
            parts.append(runs_text(block.runs))
        elif isinstance(block, KeyValueBlock):
            parts.extend(f"{label}: {runs_text(value)}" for label, value in block.pairs)
        elif isinstance(block, TableBlock):
            parts.extend(c.header for c in block.columns)
            parts.extend(runs_text(cell) for row in block.rows for cell in row)
        elif isinstance(block, CoverBlock):
            parts.extend(f"{label}: {value}" for label, value in block.info_rows)
            parts.append(block.title)
        elif isinstance(block, MetricRowBlock):
            parts.extend(f"{label} {value} {unit}" for label, value, unit in block.metrics)
        elif isinstance(block, ImageBlock):
            parts.append(block.caption)
        elif isinstance(block, ImageGridBlock):
            parts.extend(caption for _image, caption in block.images)
        else:
            items = getattr(block, "items", None)
            if items:
                parts.extend(runs_text(item) if not isinstance(item, str) else item
                             for item in items)
    return "\n".join(parts)


def _reaches(spec: FieldSpec, expected: str, printed: str) -> bool:
    if spec.report_role is not ReportRole.BULLETS:
        return expected in printed
    lines = [line.strip() for part in expected.split("\n")
             for line in part.split(";") if line.strip()]
    return bool(lines) and all(line in printed for line in lines)


def _render(template_id: str) -> tuple[Any, list[str]]:
    return build_report(
        _workshop_data(), template_id, _resolver,
        meta=ReportMeta(title="Sambalpuri Ikat", generated_at="2026-08-16T00:00:00Z"),
    )


FULL_TEMPLATES = ("DCH_STANDARD", "DIC_STANDARD", "DETAILED_TECHNICAL")


@pytest.mark.parametrize("template_id", FULL_TEMPLATES)
def test_every_carried_field_reaches_the_document(template_id):
    document, _warnings = _render(template_id)
    printed = _document_text(document)
    missing: list[str] = []
    for entity_key, row in _hydrated_rows().items():
        for target, value in row.items():
            spec = _ENTITIES[entity_key].field(target)
            if spec is None or spec.type is FieldType.REF or spec.type.is_media:
                continue
            expected = format_value(spec, value)
            if expected and not _reaches(spec, expected, printed):
                missing.append(f"{entity_key}.{target} = {expected!r}")
    assert not missing, (
        f"{template_id} printed no trace of {len(missing)} carried value(s): "
        + "; ".join(missing)
        + f"\n--- what the document actually said ---\n{printed}"
    )
