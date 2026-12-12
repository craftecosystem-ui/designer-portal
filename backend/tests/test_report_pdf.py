import pathlib
import re
from io import BytesIO

from pypdf import PdfReader

from app.services.report_model import (
    DocumentBuilder,
    HeadingBlock,
    ParagraphBlock,
    ReportMeta,
    TocBlock,
    runs_of,
)
from app.services.report_pdf import render_pdf


def _meta(**kw) -> ReportMeta:
    base = {"title": "Workshop", "generated_at": "2026-01-01T00:00:00Z"}
    base.update(kw)
    return ReportMeta(**base)


def _pages(pdf: bytes) -> list[str]:
    reader = PdfReader(BytesIO(pdf))
    return [" ".join((page.extract_text() or "").split()) for page in reader.pages]


def _long_document(headings: int = 150):
    builder = DocumentBuilder(meta=_meta())
    builder.add(TocBlock(title="Contents", depth=1))
    for i in range(1, headings + 1):
        builder.add(HeadingBlock(
            level=1, runs=runs_of(f"Section marker {i:03d}"), number=str(i), bookmark=f"h{i}",
        ))
        builder.add(ParagraphBlock(runs=runs_of("body " * 80)))
    return builder.build()


def test_every_page_number_the_contents_prints_is_the_page_the_section_is_on():
    pdf, _dropped = render_pdf(_long_document(), lambda _ref: None)
    pages = _pages(pdf)

    toc_indexes = [i for i, text in enumerate(pages) if "........." in text]
    assert toc_indexes, "the contents page did not render at all"
    assert len(toc_indexes) > 1, "this document must produce a MULTI-page contents to be a test"
    first_body = max(toc_indexes) + 1
    contents = " ".join(pages[i] for i in toc_indexes)

    checked = 0
    for i in (1, 2, 40, 90, 150):
        label = f"{i}. Section marker {i:03d}"
        printed = re.search(re.escape(label) + r" (\d+)", contents)
        assert printed, f"the contents does not list {label!r}"
        actual = next(
            (j + 1 for j in range(first_body, len(pages))
             if f"Section marker {i:03d}" in pages[j]),
            None,
        )
        assert actual, f"{label!r} never appears in the body"
        assert int(printed.group(1)) == actual, (
            f"the contents sends a reader to page {printed.group(1)} for {label!r}, "
            f"which is on page {actual}"
        )
        checked += 1
    assert checked == 5


def test_the_runtime_image_installs_the_fonts_a_report_needs():
    dockerfile = (
        pathlib.Path(__file__).resolve().parents[1] / "Dockerfile"
    ).read_text(encoding="utf-8")
    runtime = dockerfile.split("AS runtime", 1)
    assert len(runtime) == 2, "the runtime stage is not named the way this test expects"
    for package in ("fonts-noto-core", "fonts-dejavu-core"):
        assert package in runtime[1], (
            f"{package} is not installed in the runtime stage; the deployed PDF prints boxes"
        )
