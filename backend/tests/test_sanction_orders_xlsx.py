from __future__ import annotations

import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import Workbook, load_workbook

from app.services import sanction_orders_xlsx as reader
from app.services.sanction_orders_xlsx import (
    MAX_SANCTION_ROWS,
    SanctionXlsxError,
    build_sanction_pro_forma,
    parse_sanction_workbook,
)
from app.services.xlsx_table import FormulaCell, ParseProblem

HEADINGS = [
    "Sanction Order No.",
    "Sanction Date",
    "Sanctioned Amount",
    "Designer Name(s)",
    "Designer Email(s)",
    "Remarks",
]


def sheet_of(rows: list[tuple], *, headings: list[str] | None = None) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = reader.SHEET_ORDERS
    for index, label in enumerate(headings or HEADINGS, start=1):
        ws.cell(row=1, column=index, value=label)
    for r, values in enumerate(rows, start=2):
        for c, value in enumerate(values, start=1):
            ws.cell(row=r, column=c, value=value)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def problems_on(parsed, row: int, severity: str | None = None) -> list[ParseProblem]:
    return [
        problem
        for problem in parsed.problems
        if problem.row == row and (severity is None or problem.severity == severity)
    ]


def test_the_pro_forma_round_trips_through_its_own_reader() -> None:
    wb = load_workbook(io.BytesIO(build_sanction_pro_forma()))
    ws = wb[reader.SHEET_ORDERS]
    ws.append(["SO/2026/42", date(2026, 4, 3), 450000, "Ramesh Kumar", "r.kumar@gmail.com", "ok"])
    buffer = io.BytesIO()
    wb.save(buffer)

    parsed = parse_sanction_workbook(buffer.getvalue(), filename="orders.xlsx")
    assert parsed.sheet == reader.SHEET_ORDERS
    assert parsed.sourceFilename == "orders.xlsx"
    assert len(parsed.rows) == 1
    row = parsed.rows[0]
    assert row.sanctionOrderNo == "SO/2026/42"
    assert row.sanctionOrderDate == date(2026, 4, 3)
    assert row.sanctionAmount == Decimal("450000.00")
    assert row.designerNames == ["Ramesh Kumar"]
    assert row.designerEmails == ["r.kumar@gmail.com"]
    assert row.notes == "ok"
    assert problems_on(parsed, 2) == []


def test_a_numeric_cell_never_becomes_a_binary_float() -> None:
    problems: list[ParseProblem] = []
    got = reader.read_amount(0.1, sheet="s", row=2, problems=problems)
    assert got == Decimal("0.1")
    assert str(got) == "0.1"
    assert got != Decimal(0.1)  # noqa: RUF032


@pytest.mark.parametrize("cell", ["abc", "45000 to 50000", "forty five thousand"])
def test_an_amount_with_no_single_figure_in_it_is_refused_and_not_guessed(cell) -> None:
    problems: list[ParseProblem] = []
    assert reader.read_amount(cell, sheet="s", row=2, problems=problems) is None
    assert problems and problems[0].severity == "error"


def test_zero_and_negative_amounts_are_refused() -> None:
    for cell in (0, "0.00", -5):
        problems: list[ParseProblem] = []
        assert reader.read_amount(cell, sheet="s", row=2, problems=problems) is None
        assert problems and problems[0].severity == "error"


def test_a_formula_with_no_cached_result_is_an_error_and_not_an_empty_cell() -> None:
    problems: list[ParseProblem] = []
    assert reader.read_amount(FormulaCell("=B2*2"), sheet="s", row=2, problems=problems) is None
    assert problems[0].severity == "error"
    assert "formula" in problems[0].reason


def test_a_sheet_beyond_the_row_ceiling_is_cut_and_says_where() -> None:
    rows = [(f"SO/{i}", "03/04/2026", "1000", "A", f"a{i}@x.com", None) for i in range(MAX_SANCTION_ROWS + 3)]
    parsed = parse_sanction_workbook(sheet_of(rows))
    assert len(parsed.rows) == MAX_SANCTION_ROWS
    ceiling = [p for p in parsed.problems if "more than" in p.reason and p.severity == "error"]
    assert ceiling, parsed.problems
    assert str(MAX_SANCTION_ROWS) in ceiling[0].reason


def test_a_workbook_with_no_order_number_column_is_refused_whole() -> None:
    with pytest.raises(SanctionXlsxError) as caught:
        parse_sanction_workbook(sheet_of([("x",)], headings=["Something Else"]))
    assert "Sanction Order No." in str(caught.value)


def test_a_sheet_with_the_headings_and_no_rows_is_refused_whole() -> None:
    with pytest.raises(SanctionXlsxError) as caught:
        parse_sanction_workbook(sheet_of([]))
    assert "no rows under it" in str(caught.value)
