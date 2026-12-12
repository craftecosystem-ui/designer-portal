import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_ai_layers import (
    AiLayerItem,
    ai_layer_annexure_blocks,
    attach_ai_layers,
)
from app.services.report_builder import WorkshopData, build_report
from app.services.report_model import ImageRef, ParagraphBlock, ReportMeta, TableBlock, runs_text
from app.services.report_templates import TEMPLATES, apply_report_settings


def _layer(**kw) -> AiLayerItem:
    base = {
        "layer_id": "layer_1",
        "kind": "CLEANED_TRANSCRIPT",
        "tier": "TIER_3",
        "provider": "deepgram",
        "model_id": "nova-3",
        "language": "multi",
        "produced_at": "2026-03-04T10:00:00Z",
        "accepted": True,
        "accepted_at": "2026-08-12T09:00:00Z",
        "accepted_by": "A. Designer",
        "accepted_by_id": "cmld8x0a10000gzsy4t9v2b1q",
        "source_kind": "MEDIA",
        "source_id": "media_7",
        "source_label": "Artisan's spoken explanation",
        "text": "**Interviewer:** How is the dabu paste made?\n\n**Artisan:** With mud and gum arabic.",
    }
    base.update(kw)
    return AiLayerItem(**base)


def _text_of(blocks) -> str:
    out: list[str] = []
    for block in blocks:
        if isinstance(block, ParagraphBlock):
            out.append(runs_text(block.runs))
        elif isinstance(block, TableBlock):
            out.extend(runs_text(cell) for row in block.rows for cell in row)
            if block.caption:
                out.append(block.caption)
        else:
            out.append(getattr(block, "text", "") or "")
    return "\n".join(out)


def test_an_unaccepted_layer_prints_nothing_at_all():
    assert ai_layer_annexure_blocks([_layer(accepted=False)]) == ()


def test_a_withheld_layer_keeps_its_provenance_and_loses_only_the_recordings_content():
    withheld = _layer(text="", text_withheld=True)
    blocks = ai_layer_annexure_blocks([withheld])
    text = _text_of(blocks)
    assert "AI-cleaned transcript" in text
    assert "online, by a hosted model" in text
    assert "A. Designer" in text
    assert "may not read" in text
    assert "dabu" not in text
    assert "gum arabic" not in text


def test_a_withheld_layer_is_still_dropped_when_nobody_accepted_it():
    assert ai_layer_annexure_blocks([_layer(text="", text_withheld=True, accepted=False)]) == ()


def _data() -> WorkshopData:
    return WorkshopData(workshop_id="w1", title="Workshop")


def _resolver(media_id: str):
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/png")


def _meta() -> ReportMeta:
    return ReportMeta(title="Design & Prototype Workshop")


def test_a_report_asked_for_the_annexure_carries_the_accepted_layer():
    data = _data()
    attach_ai_layers(data, [_layer()])
    template = apply_report_settings(TEMPLATES[0], None, include_ai_layers=True)
    doc, _warnings = build_report(
        data, TEMPLATES[0].id, _resolver, meta=_meta(), template=template
    )
    text = _text_of(doc.blocks)
    assert "AI-cleaned transcript" in text
    assert "dabu" in text
    assert "A. Designer" in text


def test_a_report_not_asked_for_the_annexure_carries_nothing_of_it():
    data = _data()
    attach_ai_layers(data, [_layer()])
    doc, _warnings = build_report(data, TEMPLATES[0].id, _resolver, meta=_meta())
    assert "AI-cleaned transcript" not in _text_of(doc.blocks)
