
import pytest

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_builder import WorkshopData, build_report
from app.services.report_model import ImageBlock, ImageGridBlock, ImageRef, ReportMeta
from app.services.stage_schema import FieldType, ReportRole, stages

SKETCH = "sketch"
PROTOTYPE = "prototype"


def _stage_of(entity_key: str) -> str:
    found = [s.key for s in stages() for e in s.entities if e.key == entity_key]
    assert found, f"no stage declares {entity_key}"
    assert len(found) == 1, (
        f"{entity_key} is declared on {found}; the sketches page resolves its stage by asking which "
        f"stage declares this entity, and that question needs exactly one answer"
    )
    return found[0]


def _entity(entity_key: str):
    stage_key = _stage_of(entity_key)
    stage = next(s for s in stages() if s.key == stage_key)
    return next(e for e in stage.entities if e.key == entity_key)


def _meta() -> ReportMeta:
    return ReportMeta(title="Workshop", subtitle="Cluster", generated_at="2026-08-24T00:00:00Z")


class _Resolver:
    def __init__(self) -> None:
        self.asked: list[str] = []

    def __call__(self, media_id: str) -> ImageRef:
        self.asked.append(media_id)
        return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/jpeg")


def _text(document) -> str:
    out: list[str] = []

    def harvest(value) -> None:
        if isinstance(value, str):
            out.append(value)
            return
        if isinstance(value, (list, tuple)):
            for item in value:
                harvest(item)
            return
        text = getattr(value, "text", None)
        if isinstance(text, str):
            out.append(text)
        for slot in getattr(value, "__slots__", ()) or ():
            if slot != "text":
                harvest(getattr(value, slot, None))

    for block in document.blocks:
        harvest(block)
    return " | ".join(out)


def _placed_images(document) -> list[str]:
    out: list[str] = []
    for block in document.blocks:
        if isinstance(block, ImageBlock):
            out.append(block.image.source)
        elif isinstance(block, ImageGridBlock):
            out.extend(image.source for image, _caption in block.images)
    return out


def _report(collections: dict, template_id: str = "DETAILED_TECHNICAL"):
    resolver = _Resolver()
    document, warnings = build_report(
        WorkshopData(
            workshop_id="w1",
            title="Workshop",
            singletons={"WORKSHOP_SETUP": {"workshopTitle": "W"}},
            collections=collections,
        ),
        template_id,
        resolver,
        meta=_meta(),
    )
    return document, warnings, resolver


def _probe_value(spec, marker: str):
    t = spec.type
    if t is FieldType.RICH_TEXT:
        return {"blocks": [{"kind": "PARAGRAPH", "spans": [{"text": marker}]}]}, marker
    if t in (FieldType.TEXT, FieldType.LONG_TEXT, FieldType.URL, FieldType.PHONE, FieldType.EMAIL):
        return marker, marker
    if t is FieldType.TAGS:
        return [marker], marker
    if t is FieldType.MULTI_ENUM:
        return [marker], None
    if t is FieldType.ENUM:
        return marker, None
    if t is FieldType.BOOL:
        return True, None
    if t is FieldType.INT:
        return 7, None
    if t in (FieldType.DECIMAL, FieldType.PERCENT):
        return 7.5, None
    if t is FieldType.MONEY:
        return "1234", None
    if t is FieldType.DATE:
        return "2026-08-20", None
    if t is FieldType.TIME:
        return "10:30", None
    if t is FieldType.GEO:
        return {"lat": 20.5, "lon": 84.5}, None
    if t is FieldType.REF:
        return "ent_other", None
    if t in (FieldType.IMAGE, FieldType.IMAGE_LIST):
        return ([marker] if t is FieldType.IMAGE_LIST else marker), None
    if t.is_media:
        return marker, None
    raise AssertionError(f"{t.value} has no probe value; add one rather than skipping the field")


@pytest.mark.parametrize("entity_key", [SKETCH, PROTOTYPE])
def test_no_field_of_a_sketch_or_a_prototype_reaches_no_section(entity_key):
    entity = _entity(entity_key)
    stage_key = _stage_of(entity_key)
    row: dict[str, object] = {"_entryId": "ent_probe"}
    expected: dict[str, tuple[object, object]] = {}
    for spec in entity.fields:
        if spec.deprecated or spec.report_role is ReportRole.HIDDEN:
            continue
        marker = f"Zqx{spec.key}"
        value, text = _probe_value(spec, marker)
        row[spec.key] = value
        expected[spec.key] = (spec, text)

    document, _warnings, resolver = _report({stage_key: {entity_key: [row]}})
    printed = _text(document)
    placed = set(_placed_images(document)) | set(resolver.asked)

    unprinted: list[str] = []
    for key, (spec, text) in expected.items():
        if spec.type in (FieldType.IMAGE, FieldType.IMAGE_LIST):
            if f"Zqx{key}" not in placed:
                unprinted.append(f"{key} ({spec.type.value}, no picture placed)")
            continue
        if spec.report_role is ReportRole.CAPTION:
            if f"Zqx{key}" not in printed:
                unprinted.append(f"{key} (CAPTION, text not on the page)")
            continue
        if spec.label not in printed and (text is None or str(text) not in printed):
            unprinted.append(f"{key} ({spec.type.value}/{spec.report_role.value})")

    assert not unprinted, (
        f"{entity_key} fields captured on the sketches and prototypes page that reach no section of "
        f"the archival report: {unprinted}. Give each one a printing report_role, or declare HIDDEN "
        f"with the reason, so that 'captured' and 'printed' cannot silently disagree"
    )
