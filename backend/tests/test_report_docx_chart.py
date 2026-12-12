import re
import zipfile
from io import BytesIO
from xml.etree import ElementTree as ET

import openpyxl

from app.services.report_docx import render_docx
from app.services.report_model import (
    ChartBlock,
    ChartKind,
    DocumentBuilder,
    ReportMeta,
)

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
SERIES = (("Material", 562.5), ("Labour", 900.0), ("Transport", -40.0), ("Dye", 12345678.0))


def _meta() -> ReportMeta:
    return ReportMeta(title="Workshop Report", generated_at="2026-08-07T00:00:00Z")


def _render(*blocks) -> zipfile.ZipFile:
    builder = DocumentBuilder(meta=_meta())
    for block in blocks:
        builder.add(block)
    data, _dropped = render_docx(builder.build(), lambda _ref: None)
    return zipfile.ZipFile(BytesIO(data))


def _chart(kind: ChartKind, **kw) -> ChartBlock:
    base = {"series": SERIES, "title": f"{kind.value} figure", "unit": "INR"}
    base.update(kw)
    return ChartBlock(kind=kind, **base)


def test_every_chart_part_is_well_formed_xml():
    z = _render(*[_chart(kind) for kind in ChartKind])
    for name in z.namelist():
        if name.endswith((".xml", ".rels")):
            ET.fromstring(z.read(name))
    assert z.testzip() is None


def test_every_chart_reference_resolves_to_a_part_that_exists():
    z = _render(*[_chart(kind) for kind in ChartKind])
    doc = z.read("word/document.xml").decode()
    rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
    declared = {r.get("Id"): r.get("Target") for r in rels.findall(REL + "Relationship")}
    used = set(re.findall(r'r:id="(cId\d+)"', doc))
    assert len(used) == 5
    for rid in used:
        assert rid in declared, f"{rid} used in document.xml but never declared"
        assert f"word/{declared[rid]}" in z.namelist()


def test_the_embedded_workbook_is_a_real_xlsx_that_opens():
    z = _render(_chart(ChartKind.BAR))
    book = openpyxl.load_workbook(BytesIO(z.read("word/embeddings/chart1.xlsx")))
    sheet = book["Sheet1"]
    assert [[c.value for c in row] for row in sheet.iter_rows()] == [
        [None, "BAR figure"],
        ["Material", 562.5], ["Labour", 900], ["Transport", -40], ["Dye", 12345678],
    ]


def test_xml_entities_in_a_category_are_escaped_in_both_the_chart_and_the_workbook():
    block = ChartBlock(kind=ChartKind.PIE, title='R&D "core"', series=(("A<B", 1.0), ("C&D", 2.0)))
    z = _render(block)
    ET.fromstring(z.read("word/charts/chart1.xml"))
    book = openpyxl.load_workbook(BytesIO(z.read("word/embeddings/chart1.xlsx")))
    assert [c.value for c in book["Sheet1"]["A"]][1:] == ["A<B", "C&D"]
