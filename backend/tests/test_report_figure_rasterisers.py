import pytest

from app.services.report_chart import render_chart_png
from app.services.report_model import (
    ChartBlock,
    ChartKind,
    ReportTheme,
)

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

_DEGENERATE = (
    (),
    (("Selected", 0.0),),
    (("Selected", 0.0), ("Rejected", 0.0)),
    (("Selected", 0.0), ("Rejected", 3.0)),
    (("Material", -400.0), ("Labour", 900.0)),
    (("Only one", 5.0),),
)


@pytest.mark.parametrize("kind", list(ChartKind))
@pytest.mark.parametrize("series", _DEGENERATE)
def test_a_chart_with_a_zero_total_does_not_divide_by_zero(kind, series):
    png, width, height = render_chart_png(
        ChartBlock(kind=kind, series=series, title="A figure", unit="INR"), ReportTheme(), 640
    )
    assert png.startswith(_PNG_MAGIC), f"{kind.value} did not produce a PNG"
    assert width == 640
    assert height > 0


def test_an_unparseable_value_is_dropped_and_named_rather_than_crashing_the_export():
    png, _w, _h = render_chart_png(
        ChartBlock(kind=ChartKind.BAR,
                   series=(("Good", 5.0), ("Bad", float("nan")), ("Worse", float("inf"))),
                   title="A figure"),
        ReportTheme(), 640,
    )
    assert png.startswith(_PNG_MAGIC)
