import re
import struct
import zipfile
import zlib
from io import BytesIO
from xml.etree import ElementTree as ET

from app.services.report_docx import render_docx
from app.services.report_model import (
    CalloutBlock,
    ChartBlock,
    ChartKind,
    CoverBlock,
    DocumentBuilder,
    ImageBlock,
    ImageGridBlock,
    ImageRef,
    MetricRowBlock,
    PageBreakBlock,
    ParaStyle,
    ReportMeta,
    SignatureBlock,
    SpacerBlock,
    TableBlock,
    TableColumn,
    TocBlock,
    runs_of,
)

CT = "{http://schemas.openxmlformats.org/package/2006/content-types}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
def _png(width: int, height: int, rgb: tuple[int, int, int] = (120, 90, 60)) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        payload = tag + data
        return (struct.pack(">I", len(data)) + payload
                + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def _jpeg(width: int, height: int) -> bytes:
    return (
        b"\xff\xd8"
         b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x01\x01\x00" + b"\x00\x01"
        + b"\x00\x01" + b"\x00\x00"
        + b"\xff\xc0" + struct.pack(">H", 17) + b"\x08"
        + struct.pack(">HH", height, width) + b"\x03" + b"\x01\x11\x00\x02\x11\x01\x03\x11\x01"
        + b"\xff\xd9"
    )


IMAGES = {"p": _png(400, 300), "j": _jpeg(640, 480), "portrait": _png(300, 400)}


def _loader(ref: ImageRef) -> bytes | None:
    return IMAGES.get(ref.source)


def _meta(**kw) -> ReportMeta:
    base = {"title": "Workshop Report", "subtitle": "Bargarh Cluster", "author": "A. Sharma",
                "header_text": "hdr", "footer_text": "ftr", "generated_at": "2026-08-07T00:00:00Z"}
    base.update(kw)
    return ReportMeta(**base)


def _render(build) -> tuple[zipfile.ZipFile, str, list[str]]:
    b = DocumentBuilder(meta=_meta())
    build(b)
    data, dropped = render_docx(b.build(), _loader)
    z = zipfile.ZipFile(BytesIO(data))
    return z, z.read("word/document.xml").decode("utf-8"), dropped


def _all_blocks(b: DocumentBuilder) -> None:
    b.add(CoverBlock(
        title="T", subtitle="S", org_lines=("Ministry",),
        logo=ImageRef("p", 400, 300, mime_type="image/png"),
        hero_image=ImageRef("j", 640, 480, mime_type="image/jpeg"),
        info_rows=(("Craft", "Ikat"), ("Cluster", "Bargarh")),
        footer_lines=("Submitted to DCH",),
    ))
    b.add(TocBlock(depth=3))
    b.heading("Introduction", 1)
    b.para("Lead paragraph.", style=ParaStyle.LEAD)
    b.para("Body with <angle> & \"quote\" and 'apostrophe'.")
    b.para("A quote.", style=ParaStyle.QUOTE)
    b.para("A note.", style=ParaStyle.NOTE)
    b.heading("Detail", 2)
    b.bullets(["one", "two"])
    b.bullets(["first", "second"], ordered=True)
    b.key_values([("Craft", "Ikat"), ("State", "Odisha")], columns=2)
    b.add(TableBlock(
        columns=(TableColumn("Item", 60.0), TableColumn("Amount", 40.0, numeric=True)),
        rows=((runs_of("Yarn"), runs_of("562.50")), (runs_of("Dye"), runs_of("192.00"))),
        total_row=(runs_of("Total"), runs_of("754.50")),
        caption="Table 1",
    ))
    b.add(ImageBlock(image=ImageRef("p", 400, 300, mime_type="image/png"), caption="Fig 1"))
    b.add(ImageGridBlock(
        images=((ImageRef("portrait", 300, 400, rotation_deg=90, mime_type="image/png"), "a"),
                (ImageRef("j", 640, 480, mime_type="image/jpeg"), "b")),
        columns=2, caption="Fig 2",
    ))
    for kind in ChartKind:
        b.add(ChartBlock(kind=kind, series=(("Material", 562.5), ("Labour", 900.0)),
                         title=f"{kind.value} figure", unit="INR", caption="Fig 3"))
    b.add(MetricRowBlock(metrics=(("Designs", "12", ""), ("Cost", "3905", "INR"))))
    b.add(CalloutBlock(kind="WARNING", title="Care", runs=runs_of("watch the weft")))
    b.add(SpacerBlock(height_pct=4.0))
    b.add(PageBreakBlock())
    b.add(SignatureBlock(signatories=(("A", "Designer"), ("B", "Officer"))))


def test_every_block_type_survives_a_round_trip():
    z, _doc, dropped = _render(_all_blocks)
    assert dropped == []
    assert z.testzip() is None
    for part in z.namelist():
        if part.endswith((".xml", ".rels")):
            ET.fromstring(z.read(part))


def test_every_relationship_reference_resolves():
    z, doc, _ = _render(_all_blocks)
    rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
    declared = {r.get("Id"): r.get("Target") for r in rels.findall(REL + "Relationship")}
    used = set(re.findall(r'r:(?:id|embed)="([^"]+)"', doc))
    assert used, "the fixture should reference at least the header, footer and images"
    for rid in used:
        assert rid in declared, f"{rid} used in document.xml but not declared"
    for target in declared.values():
        assert f"word/{target}" in z.namelist(), target


def test_xml_entities_are_escaped_in_body_text():
    z, doc, _ = _render(lambda b: b.para('Weft <must> be "combed" & set'))
    assert "&lt;must&gt;" in doc and "&amp;" in doc and "&quot;" in doc
    ET.fromstring(z.read("word/document.xml"))


def test_illegal_codepoints_never_reach_the_part():
    z, _doc, _ = _render(lambda b: b.para("a" + chr(0xD83D) + chr(0x07) + "b"))
    ET.fromstring(z.read("word/document.xml"))


def test_unloadable_image_is_dropped_with_a_warning_not_an_exception():
    z, doc, dropped = _render(
        lambda b: b.add(ImageBlock(image=ImageRef("nope", 10, 10), caption="gone"))
    )
    assert dropped == ["nope"]
    assert "<w:drawing>" not in doc
    ET.fromstring(z.read("word/document.xml"))


def test_non_image_bytes_are_dropped_rather_than_embedded():
    b = DocumentBuilder(meta=_meta())
    b.add(ImageBlock(image=ImageRef("bad", 10, 10)))
    data, dropped = render_docx(b.build(), lambda ref: b"definitely not a picture")
    assert dropped == ["bad"]
    assert "<w:drawing>" not in zipfile.ZipFile(BytesIO(data)).read("word/document.xml").decode()
