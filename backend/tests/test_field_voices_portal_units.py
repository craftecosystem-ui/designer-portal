from __future__ import annotations

from typing import Any

import pytest

from app.services import field_voices_portal as adapter

CONTRACT_TYPED_TRANSCRIPTS = {
    ("TRADITIONAL_PROCESS_BASELINE", "traditionalProcess", "artisanAudio"): "artisanAudioTranscript",
    ("TRADITIONAL_PROCESS_BASELINE", "processStep", "stepAudio"): "stepAudioTranscript",
    ("MARKET_SURVEY_CAPTURE", "surveyResponse", "voiceNote"): "voiceTranscript",
    ("PROTOTYPE_DEVELOPMENT", "prototype", "audioNarration"): "audioTranscript",
    ("SKETCH_REVIEW", "sketchReview", "voiceFeedback"): "voiceFeedbackTranscript",
    ("WORKSHOP_OUTCOMES", "outcomes", "feedbackAudio"): "feedbackTranscript",
}
CONTRACT_NEVER_FIELDS = {
    "workshopPlan.designerSignature", "workshopPlan.designerCv", "certificate.signatureImage",
    "certificate.certificateFile",
}
def _stage_of(entity: str) -> str:
    return next(s.key for s in adapter.stages() for e in s.entities if e.key == entity)


def test_the_typed_transcripts_and_never_fields_are_the_contracts_and_name_real_fields() -> None:
    assert adapter.TYPED_TRANSCRIPTS == CONTRACT_TYPED_TRANSCRIPTS
    assert {f"{entity}.{field}" for _stage, entity, field in adapter.NEVER_FIELDS} == CONTRACT_NEVER_FIELDS
    specs = adapter._specs()
    for (stage, entity, field), typed in adapter.TYPED_TRANSCRIPTS.items():
        known = {f.key for f in specs[(stage, entity)][1].fields}
        assert field in known and typed in known
    for stage, entity, field in adapter.NEVER_FIELDS | adapter.DESIGNER_PORTRAITS:
        assert field in {f.key for f in specs[(stage, entity)][1].fields}, (stage, entity, field)


def _placements(stage: str, entity: str, data: dict[str, Any], stream: str, participants: dict[str, list[str]] | None = None) -> list[Any]:
    found = adapter._specs()[(stage, entity)]
    row = {"id": "row1", "designWorkshopId": "dw1", "stageKey": stage, "entityKey": entity, "data": data}
    return adapter._row_placements(stream, row, found[0], found[1], participants or {})


@pytest.mark.parametrize("never", ["certificate.signatureImage", "workshopPlan.designerSignature"])
def test_every_legal_floor_field_is_an_unlisted_placement(never: str) -> None:
    entity, field = never.split(".")
    found = _placements(_stage_of(entity), entity, {field: ["m1"]}, "images")
    assert [(p.media_id, p.field_key, p.listed) for p in found] == [("m1", field, False)]
