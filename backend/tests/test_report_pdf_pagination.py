from io import BytesIO

import pytest
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics

from app.services.report_model import (
    DocumentBuilder,
    KeyValueBlock,
    ReportMeta,
    TableBlock,
    TableColumn,
    runs_of,
)
from app.services.report_pdf import render_pdf

LONG_ANSWER = "The designer wrote a very long answer in a single long-text field. " * 90


def _meta(**kw) -> ReportMeta:
    base = {"title": "Workshop", "generated_at": "2026-01-01T00:00:00Z"}
    base.update(kw)
    return ReportMeta(**base)


class _Piece:
    __slots__ = ("page", "text", "x0", "x1", "y")

    def __init__(self, page: int, text: str, x0: float, x1: float, y: float) -> None:
        self.page = page
        self.text = text
        self.x0 = x0
        self.x1 = x1
        self.y = y


def _measurable_faces() -> dict[str, str]:
    index: dict[str, str] = {}
    names = list(pdfmetrics.getRegisteredFontNames())
    for registered in names:
        try:
            face = pdfmetrics.getFont(registered).face
        except Exception:  # noqa: BLE001 - a name the registry lists but cannot resolve
            continue
        ps_name = getattr(face, "name", None)
        if isinstance(ps_name, bytes):
            ps_name = ps_name.decode("latin-1", "replace")
        if ps_name:
            index.setdefault(str(ps_name), registered)
    for registered in names:
        index.setdefault(registered, registered)
    return index


def _registered_name(base_font: str, faces: dict[str, str]) -> str:
    name = str(base_font).lstrip("/").split("+")[-1]
    candidates = [name]
    head, _, tail = name.rpartition("-")
    if head and tail.isdigit():
        candidates.append(head)
    for candidate in candidates:
        if candidate in faces:
            return faces[candidate]
    raise AssertionError(
        f"cannot measure text drawn in /BaseFont {base_font!r}: no registered face answers to any "
        f"of {candidates}. Registered: {sorted(faces)}. Every assertion in this module is made "
        f"against a measured advance width, so resolve the face — do not let it estimate."
    )


def _pieces(pdf: bytes) -> tuple[list[_Piece], float, float]:
    reader = PdfReader(BytesIO(pdf))
    faces = _measurable_faces()
    out: list[_Piece] = []
    for number, page in enumerate(reader.pages, 1):

        def visit(text, _cm, tm, font_dict, font_size, number=number):
            if not text.strip():
                return
            drawn = text.strip()
            base = _registered_name(str((font_dict or {}).get("/BaseFont", "")), faces)
            size = font_size or 10.0
            width = pdfmetrics.stringWidth(drawn, base, size)
            out.append(_Piece(number, drawn, tm[4], tm[4] + width, tm[5]))

        page.extract_text(visitor_text=visit)
    box = reader.pages[0].mediabox
    return out, float(box.width), float(box.height)


def _over_tall_table():
    builder = DocumentBuilder(meta=_meta())
    builder.add(TableBlock(
        columns=(TableColumn(header="Field", width_pct=30.0),
                 TableColumn(header="Value", width_pct=70.0)),
        rows=((runs_of("Notes"), runs_of(LONG_ANSWER)),
              (runs_of("After"), runs_of("the row that follows the long one"))),
    ))
    return builder.build()


def _over_tall_key_values():
    builder = DocumentBuilder(meta=_meta())
    builder.add(KeyValueBlock(pairs=(
        ("Notes", runs_of(LONG_ANSWER)),
        ("After", runs_of("the row that follows the long one")),
    )))
    return builder.build()


@pytest.mark.parametrize("document,label", [
    (_over_tall_table(), "table"),
    (_over_tall_key_values(), "key/value grid"),
])
def test_splitting_an_over_tall_cell_keeps_every_word_of_it(document, label):
    pdf, _dropped = render_pdf(document, lambda _ref: None)
    pieces, _width, _height = _pieces(pdf)
    drawn = " ".join(p.text for p in pieces)
    assert drawn.count("long-text") == LONG_ANSWER.count("long-text"), (
        f"the {label} lost sentences: {drawn.count('long-text')} of "
        f"{LONG_ANSWER.count('long-text')} survived the split"
    )
    assert "the row that follows the long one" in " ".join(drawn.split()), (
        "the row after the over-tall one must still be drawn"
    )
