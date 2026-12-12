import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_builder import (
    ReportBuilder,
    WorkshopData,
    format_value,
)
from app.services.report_model import (
    ImageRef,
    ReportMeta,
)
from app.services.report_templates import template
from app.services.stage_schema import (
    Cardinality,
    EntitySpec,
    FieldSpec,
    FieldType,
    ReportRole,
)

_DOC = {
    "blocks": [
        {"kind": "PARAGRAPH", "spans": [
            {"text": "The cluster weaves "},
            {"text": "Sambalpuri ikat", "marks": ["BOLD"]},
            {"text": " and, less often, "},
            {"text": "Pasapalli", "marks": ["ITALIC"]},
            {"text": "."},
        ]},
        {"kind": "HEADING", "level": 2, "spans": [{"text": "Recommendations"}]},
        {"kind": "ORDERED_ITEM", "spans": [{"text": "Reduce the repeat", "marks": ["BOLD"]}]},
        {"kind": "ORDERED_ITEM", "spans": [{"text": "Test a natural indigo"}]},
        {"kind": "ORDERED_ITEM", "spans": [{"text": "Cost the packaging"}]},
    ]
}


def _meta() -> ReportMeta:
    return ReportMeta(title="Workshop", generated_at="2026-08-07T00:00:00Z")


def _resolver(media_id: str) -> ImageRef:
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/jpeg")


def _builder() -> ReportBuilder:
    return ReportBuilder(WorkshopData(workshop_id="w1", title="Workshop"),
                         template("DETAILED_TECHNICAL"), _resolver, meta=_meta())


def _entity(role: ReportRole, *, required: bool = False) -> EntitySpec:
    return EntitySpec(
        key="richThing", name="DwRichThing", cardinality=Cardinality.COLLECTION,
        title="Rich thing", label_field="",
        fields=(FieldSpec(key="intro", label="Introduction", type=FieldType.RICH_TEXT,
                          required=required, report_role=role),),
    )


def _marks_in(blocks) -> set[tuple[str, bool, bool]]:
    found: set[tuple[str, bool, bool]] = set()
    for block in blocks:
        for run in getattr(block, "runs", ()) or ():
            found.add((run.text, run.bold, run.italic))
        for item in getattr(block, "items", ()) or ():
            found |= {(run.text, run.bold, run.italic) for run in item}
        for _label, value in getattr(block, "pairs", ()) or ():
            found |= {(run.text, run.bold, run.italic) for run in value}
        for row in getattr(block, "rows", ()) or ():
            for cell in row:
                found |= {(run.text, run.bold, run.italic) for run in cell}
    return found


def test_a_rich_value_never_prints_as_its_own_json():
    spec = FieldSpec(key="intro", label="Introduction", type=FieldType.RICH_TEXT)
    printed = format_value(spec, _DOC)
    assert "{" not in printed and "blocks" not in printed and "kind" not in printed
    assert "Sambalpuri ikat" in printed


def test_a_rich_field_is_never_silently_dropped_by_any_presentation():
    for role in (ReportRole.NARRATIVE, ReportRole.KEY_VALUE, ReportRole.TABLE_COLUMN):
        builder = _builder()
        entity = _entity(role)
        if role is ReportRole.TABLE_COLUMN:
            builder._render_table(entity, [{"intro": _DOC}],
                                  template("DETAILED_TECHNICAL").sections[0], 1)
        else:
            builder._render_narrative(entity, {"intro": _DOC}, 1)
        blocks = builder.doc.build().blocks
        texts = {text for text, _bold, _italic in _marks_in(blocks)}
        assert any("Sambalpuri ikat" in text for text in texts), \
            f"a filled RICH_TEXT field in role {role.value} appears nowhere"
