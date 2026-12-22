
import json
from pathlib import Path

import pytest

from app.services.report_model import (
    Align,
)
from app.services.rich_text import (
    MAX_BLOCKS,
    MAX_DOCUMENT_CHARS,
    BlockKind,
    Mark,
    RichBlock,
    RichDoc,
    RichSpan,
    from_json,
    plain_from_stored,
    to_json,
    to_report_blocks,
)


def _doc(*blocks: RichBlock) -> RichDoc:
    return RichDoc(blocks=tuple(blocks))


def test_a_document_survives_a_json_round_trip_exactly():
    original = _doc(
        RichBlock(kind=BlockKind.HEADING, level=2, spans=(RichSpan("Findings"),)),
        RichBlock(spans=(
            RichSpan("The cluster "),
            RichSpan("cannot", frozenset({Mark.BOLD, Mark.UNDERLINE})),
            RichSpan(" absorb the order."),
        ), align=Align.JUSTIFY),
        RichBlock(kind=BlockKind.BULLET_ITEM, spans=(RichSpan("Yarn supply"),)),
        RichBlock(kind=BlockKind.ORDERED_ITEM, level=1, spans=(RichSpan("Hold a clinic"),)),
        RichBlock(kind=BlockKind.QUOTE, spans=(RichSpan("It is quicker to tie.", frozenset({Mark.ITALIC})),)),
    )
    assert from_json(to_json(original)) == original


def test_codepoints_xml_cannot_carry_are_stripped():
    doc = from_json({"blocks": [{"kind": "PARAGRAPH",
                                 "spans": [{"text": "a" + chr(0xD83D) + chr(0x07) + "b"}]}]})
    assert doc.blocks[0].text == "ab"


def test_an_oversized_document_is_truncated_rather_than_accepted():
    huge = {"blocks": [{"kind": "PARAGRAPH", "spans": [{"text": "x" * 50_000}]}
                       for _ in range(20)]}
    doc = from_json(huge)
    content = sum(len(span.text) for block in doc.blocks for span in block.spans)
    assert content <= MAX_DOCUMENT_CHARS
    assert len(doc.text) <= MAX_DOCUMENT_CHARS + len(doc.blocks)


def test_the_block_count_is_bounded():
    doc = from_json({"blocks": [{"kind": "PARAGRAPH", "spans": [{"text": "x"}]}
                                for _ in range(MAX_BLOCKS + 500)]})
    assert len(doc.blocks) <= MAX_BLOCKS


def test_a_superscript_reaches_the_generated_docx_and_the_generated_pdf():
    import zipfile
    from io import BytesIO

    from app.services.report_docx import render_docx
    from app.services.report_model import DocumentBuilder, ReportMeta
    from app.services.report_pdf import render_pdf

    doc = _doc(RichBlock(spans=(
        RichSpan("Handloom, 4.5 m"),
        RichSpan("2", frozenset({Mark.SUPERSCRIPT})),
        RichSpan(" of it, dyed in H"),
        RichSpan("2", frozenset({Mark.SUBSCRIPT})),
        RichSpan("O, "),
        RichSpan("check this figure", frozenset({Mark.HIGHLIGHT})),
        RichSpan("."),
    )))

    def _document():
        builder = DocumentBuilder(meta=ReportMeta(title="v", generated_at="2026-01-01T00:00:00Z"))
        for block in to_report_blocks(to_json(doc)):
            builder.add(block)
        return builder.build()

    data, _dropped = render_docx(_document(), lambda _ref: None)
    xml = zipfile.ZipFile(BytesIO(data)).read("word/document.xml").decode()
    assert '<w:vertAlign w:val="superscript"/>' in xml
    assert '<w:vertAlign w:val="subscript"/>' in xml
    assert '<w:highlight w:val="yellow"/>' in xml

    pdf, _missing = render_pdf(_document(), lambda _ref: None)
    assert pdf.startswith(b"%PDF")


PLAIN_VECTORS = json.loads(
    (Path(__file__).resolve().parents[2] / "shared" / "rich-text-vectors.json").read_text(encoding="utf-8")
)["plain"]


@pytest.mark.parametrize("row", PLAIN_VECTORS, ids=[row["case"] for row in PLAIN_VECTORS])
def test_a_stored_value_reads_as_the_plain_text_both_clients_show(row: dict[str, str]) -> None:
    assert plain_from_stored(row["stored"]) == row["plain"]
