import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_builder import (
    ReferencedRecord,
    ReportBuilder,
    WorkshopData,
    build_report,
)
from app.services.report_model import (
    ChartBlock,
    ImageRef,
    ReportMeta,
)
from app.services.report_templates import TEMPLATES, SpecialSection, template


def _meta(**kw) -> ReportMeta:
    base = {"title": "Workshop", "subtitle": "Cluster", "generated_at": "2026-08-07T00:00:00Z"}
    base.update(kw)
    return ReportMeta(**base)


def _data(**kw) -> WorkshopData:
    base = {"workshop_id": "w1", "title": "Workshop"}
    base.update(kw)
    return WorkshopData(**base)


def _resolver(media_id: str) -> ImageRef:
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/jpeg")


def _build(data: WorkshopData, template_id: str = "DETAILED_TECHNICAL"):
    document, _warnings = build_report(data, template_id, _resolver, meta=_meta())
    return document


def _charts(document) -> list[ChartBlock]:
    return [b for b in document.blocks if isinstance(b, ChartBlock)]


def _chart(document, title_fragment: str) -> ChartBlock:
    found = [c for c in _charts(document) if title_fragment.lower() in c.title.lower()]
    assert found, (
        f"no chart titled like {title_fragment!r}; the document has "
        f"{[c.title for c in _charts(document)]}"
    )
    return found[0]


def test_the_buyer_catalogue_never_prints_the_cost_breakdown():
    catalogue = template("PHOTO_CATALOGUE")
    costing = catalogue.section_for("COSTING_MARKET_LINKAGE")
    assert costing is not None and costing.include_figures is False
    assert not any(s.special is SpecialSection.CHART for s in catalogue.sections)


def test_a_zero_total_block_is_refused_even_if_a_builder_returns_one():
    from app.services.report_model import ChartKind

    builder = ReportBuilder(_data(), template("DCH_STANDARD"), _resolver, meta=_meta())
    zeros = ChartBlock(kind=ChartKind.DONUT, title="A chart of nothing",
                       series=(("Sketches", 0.0), ("Prototypes", 0.0)))
    assert zeros.total == 0.0
    builder._chart_output_counts = lambda: zeros   # type: ignore[method-assign]
    assert builder._figure("OUTPUT_COUNTS") is None
    assert "OUTPUT_COUNTS" not in builder._drawn, \
        "a refused figure must stay undrawn, or a later section cannot try again"


def test_an_unparseable_cost_cell_does_not_poison_the_whole_breakdown():
    document = _build(_data(collections={"COSTING_MARKET_LINKAGE": {"costSheet": [
        {"materialCost": "400.00", "labourCost": "900.00"},
        {"materialCost": "not a number", "labourCost": "NaN", "packagingCost": "150.00"},
    ]}}))
    series = dict(_chart(document, "Cost by head").series)
    assert series == {"Material cost": 400.0, "Labour cost": 900.0, "Packaging": 150.0}


def test_a_referenced_photograph_the_resolver_cannot_find_is_skipped_not_fatal():
    document, _warnings = build_report(
        _data(
            collections={"WORKSHOP_PLAN_PARTICIPANTS_OPENING": {"participant": [
                {"serialNo": 1, "name": "Bhikari Meher", "artisanRef": "a1"},
            ]}},
            references={"a1": ReferencedRecord(model="Artisan", label="Bhikari Meher",
                                               photo="gone")},
        ),
        "DETAILED_TECHNICAL", lambda _media_id: None, meta=_meta(),
    )
    assert document.images == ()


def _rich(*spans: tuple[str, tuple[str, ...]], kind: str = "PARAGRAPH") -> dict:
    return {"blocks": [{"kind": kind,
                        "spans": [{"text": text, "marks": list(marks)} for text, marks in spans]}]}


def _rich_entity():
    from app.services.stage_schema import Cardinality, EntitySpec, FieldSpec, FieldType, ReportRole

    return EntitySpec(
        key="richDemo", name="DwRichDemo", cardinality=Cardinality.SINGLETON,
        title="Rich demo",
        fields=(
            FieldSpec(key="prose", label="Findings", type=FieldType.RICH_TEXT,
                      report_role=ReportRole.NARRATIVE),
            FieldSpec(key="note", label="Note", type=FieldType.RICH_TEXT,
                      report_role=ReportRole.KEY_VALUE),
        ),
    )


def _rendered(row: dict):
    builder = ReportBuilder(_data(), template("DETAILED_TECHNICAL"), _resolver, meta=_meta())
    builder._render_narrative(_rich_entity(), row, 1)
    return builder.doc.build()


def test_a_rich_text_value_never_prints_as_its_own_json():
    from app.services.report_model import runs_text

    document = _rendered({
        "prose": _rich(("A finding.", ())),
        "note": _rich(("A note.", ())),
    })
    everything = " ".join(
        runs_text(getattr(block, "runs", ()) or ())
        for block in document.blocks
    ) + " ".join(
        runs_text(value)
        for block in document.blocks
        for _label, value in getattr(block, "pairs", ()) or ()
    )
    assert "'blocks'" not in everything and "PARAGRAPH" not in everything
    assert "A finding." in everything and "A note." in everything


def test_no_template_prints_a_bare_record_id_through_a_text_field():
    from app.services.stage_schema import STAGES, FieldType, ReportRole

    printed = {section.stage_key for t in TEMPLATES for section in t.sections if section.stage_key}
    suspects = [
        (stage.key, entity.key, spec.key)
        for stage in STAGES
        for entity in stage.entities
        for spec in entity.fields
        if spec.type is FieldType.TEXT
        and spec.report_role is not ReportRole.HIDDEN
        and (spec.key.lower().endswith("id") or spec.key.lower().endswith("ref"))
    ]
    assert suspects == [("DATA_QUALITY_ARCHIVE", "mediaQualityFlag", "mediaId")], (
        f"a new TEXT field holding a record id appeared: {suspects}. It must either be a REF, or "
        f"be proven not to print a bare cuid — `_value` suppresses one, but only for TEXT."
    )
    assert "DATA_QUALITY_ARCHIVE" not in printed, (
        "stage 21 is now printed by a template. That is fine — but check the Media quality flags "
        "table, whose label field is a bare media id, actually reads legibly in the .docx and PDF."
    )
