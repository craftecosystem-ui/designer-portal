from types import SimpleNamespace

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.artisan_identity import verhoeff_ok
from app.services.identity_ocr import (
    IdentityOcrSettings,
    aadhaar_candidates,
    build_settings,
    result_from_reply,
)
from app.services.report_annexures import (
    TranscriptItem,
    annexure_warnings,
    attach_transcripts,
    transcript_annexure_blocks,
)
from app.services.report_model import (
    HeadingBlock,
    ParagraphBlock,
    TableBlock,
    runs_text,
)
from app.services.workshop_transcripts import (
    build_transcript_item,
)

VALID_AADHAAR = next(
    f"2345678901{tail:02d}" for tail in range(100) if verhoeff_ok(f"2345678901{tail:02d}")
)


def test_a_verhoeff_invalid_candidate_is_rejected():
    last = VALID_AADHAAR[-1]
    broken = VALID_AADHAAR[:-1] + ("0" if last != "0" else "1")
    assert not verhoeff_ok(broken)

    accepted, rejected = aadhaar_candidates(f"AADHAAR {broken}")
    assert accepted == []
    assert rejected == 1


def test_a_verhoeff_valid_candidate_is_returned():
    accepted, rejected = aadhaar_candidates(f"Aadhaar No. {VALID_AADHAAR}")
    assert accepted == [VALID_AADHAAR]
    assert rejected == 0


def test_result_from_reply_keeps_only_checksum_valid_numbers_and_masks_them():
    broken = VALID_AADHAAR[:-1] + ("0" if VALID_AADHAAR[-1] != "0" else "1")
    result = result_from_reply(
        {"aadhaar": [VALID_AADHAAR, broken], "pehchan": ["pm-vw 1234-ab"], "confidence": 0.88},
        "gemini",
    )
    assert [c.value for c in result.aadhaar] == [VALID_AADHAAR]
    assert result.rejected_aadhaar_count == 1
    assert result.aadhaar[0].masked == f"XXXX XXXX {VALID_AADHAAR[-4:]}"
    assert [c.value for c in result.pehchan] == ["PMVW1234AB"]
    assert result.payload()["requiresConfirmation"] is True


def test_identity_ocr_is_off_with_no_configuration():
    settings = build_settings({})
    assert settings == IdentityOcrSettings()
    assert settings.enabled is False
    assert settings.notes == ()


DIALOGUE = (
    "**Interviewer:** How long have you worked the loom?\n"
    "**Interviewee:** Since I was nine. My father set the warp.\n"
    "---\n"
    "**Interviewer:** And the dye?\n"
)


def _media(
    media_id: str, text: str, *, status: str = "COMPLETED", seconds: int = 754
) -> SimpleNamespace:
    return SimpleNamespace(
        id=media_id,
        originalFilename=f"{media_id}.m4a",
        mediaType="AUDIO",
        mimeType="audio/mp4",
        extraMetadata={"durationSeconds": seconds},
        transcriptStatus=status,
        transcriptText=text,
        recordedAt=None,
        createdAt=None,
    )


FAKE_MEDIA = [
    (
        _media("aud-1", DIALOGUE),
        ("TRADITIONAL_PROCESS_BASELINE", "traditionalProcess", "artisanAudio"),
    ),
    (
        _media("aud-2", "**Speaker 1:** The finish is what the buyer sees.", seconds=63),
        ("WORKSHOP_OUTCOMES", "outcomes", "feedbackAudio"),
    ),
]


def _items() -> list[TranscriptItem]:
    return [build_transcript_item(row, reference) for row, reference in FAKE_MEDIA]


def test_a_recording_with_no_transcript_yet_is_left_out_and_warned_about():
    pending = build_transcript_item(
        _media("aud-3", "", status="QUEUED"),
        ("SKETCH_REVIEW", "sketchReview", "voiceFeedback"),
    )
    items = [*_items(), pending]

    index = next(b for b in transcript_annexure_blocks(items) if isinstance(b, TableBlock))
    assert len(index.rows) == 2, "a recording with no text must not appear as an empty section"

    warnings = annexure_warnings(items)
    assert len(warnings) == 1
    assert "still being transcribed" in warnings[0]


def test_a_failed_recording_is_never_reported_as_one_still_on_its_way():
    stalled = build_transcript_item(
        _media("aud-4", "", status="FAILED"),
        ("SKETCH_REVIEW", "sketchReview", "voiceFeedback"),
    )
    warnings = annexure_warnings([*_items(), stalled])

    assert len(warnings) == 1
    message = warnings[0]
    assert "1 recording has no transcript and" in message
    assert "yet" not in message, "the word that promises arrival must not cover a stalled clip"
    assert "still being transcribed" not in message
    assert "will not arrive on their own" in message
    assert "saving the stage" in message


def _report(items, template_id: str = "DCH_STANDARD"):
    from app.services.report_builder import WorkshopData, build_report
    from app.services.report_model import ReportMeta

    data = WorkshopData(workshop_id="w1", title="Barpali cluster")
    if items:
        attach_transcripts(data, items)
    document, _warnings = build_report(
        data,
        template_id,
        lambda _media_id: None,
        meta=ReportMeta(title="Barpali cluster", generated_at="2026-08-08T00:00:00Z"),
    )
    return document


def test_the_annexure_reaches_a_built_report_and_not_only_its_own_block_builder():
    document = _report(_items())

    headings = [
        runs_text(b.runs) for b in document.blocks if isinstance(b, HeadingBlock)
    ]
    assert any("Annexure — Recordings and transcripts" in h for h in headings), headings
    assert "Artisan’s spoken explanation" in headings, headings

    index = [b for b in document.blocks if isinstance(b, TableBlock)
             and b.caption.startswith("Recordings transcribed during this workshop.")]
    assert len(index) == 1, "the annexure's contents table did not reach the document"
    assert len(index[0].rows) == 2
    assert "not a count of the people present" in index[0].caption

    body = " ".join(
        runs_text(b.runs) for b in document.blocks if isinstance(b, ParagraphBlock)
    )
    assert "My father set the warp" in body
    assert "**" not in body, "the stored Markdown labels were printed verbatim into the report"
