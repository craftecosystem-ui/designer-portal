from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook, load_workbook

from app.services import xlsx_table
from app.services.xlsx_table import (
    FormulaCell,
    as_text_rows,
    sheet_value_rows,
)


def _workbook_with(cells: dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for ref, value in cells.items():
        ws[ref] = value
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def _sheet(data: bytes):
    return load_workbook(BytesIO(data), data_only=True, read_only=True).worksheets[0]

@pytest.mark.parametrize("cached", ["#REF!", "#NULL!", "#DIV/0!"])
def test_a_ref_error_over_a_formula_still_reports_the_formula(cached: str):
    data = _workbook_with({"A1": "Workshop No.", "B3": cached})
    formulas = {(3, 2): "=B2&\" (2026)\""}

    values = sheet_value_rows(_sheet(data), formulas, max_rows=50)
    row3 = next(cells for number, cells in values if number == 3)
    assert isinstance(row3[1], FormulaCell), f"{cached} over a formula must become a FormulaCell"
    assert str(row3[1]) == '=B2&" (2026)"'

    text = as_text_rows(values)
    text3 = next(cells for number, cells in text if number == 3)
    assert isinstance(text3[1], FormulaCell), "the text view must not flatten the marker to ''"


def test_the_value_loader_and_the_text_loader_read_the_same_sheets():
    data = _workbook_with({"A1": "Workshop No.", "A2": "DPW/2026/017"})
    text = xlsx_table.load_sheets(data, max_sheets=4, max_rows=50)
    values = xlsx_table.load_value_sheets(data, max_sheets=4, max_rows=50)
    assert list(text) == list(values)
    for name in text:
        assert as_text_rows(values[name]) == text[name]
