from datetime import date
from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook

from app.services.annual_plan_xlsx import (
    _PRO_FORMA_COLUMNS,
    _TEXT_CAPS,
    MAX_PLAN_ROWS,
    MAX_PLAN_YEAR,
    MIN_PLAN_YEAR,
    AnnualPlanXlsxError,
    build_annual_plan_workbook,
    parse_annual_plan_workbook,
)

HEADINGS = [label for _key, label in _PRO_FORMA_COLUMNS]

def _sheet_bytes(
    rows: list[list[Any]],
    *,
    title: str = "Annual plan",
    details: list[list[Any]] | None = None,
    header: list[Any] | None = None,
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.append(list(header if header is not None else HEADINGS))
    for row in rows:
        ws.append(list(row))
    if details is not None:
        detail_sheet = wb.create_sheet(title="Details")
        for row in details:
            detail_sheet.append(list(row))
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def _row(**overrides: Any) -> list[Any]:
    values: dict[str, Any] = {key: None for key, _label in _PRO_FORMA_COLUMNS}
    values.update(overrides)
    return [values[key] for key, _label in _PRO_FORMA_COLUMNS]


def _problems(result, severity: str | None = None) -> list:
    return [p for p in result.problems if severity is None or p.severity == severity]


def test_a_generated_workbook_parses_back_to_the_rows_that_built_it():
    rows = [
        {
            "workshopNo": "DPW/2026/017",
            "plannedTitle": "Kachchh weaving, Bhuj",
            "workshopKind": "DESIGN_PROTOTYPE_DEVELOPMENT",
            "craftName": "Kachchh weaving",
            "clusterName": "Bhujodi",
            "state": "Gujarat",
            "district": "Kachchh",
            "venue": "DIC Hall, Bhuj",
            "plannedStartDate": date(2026, 3, 12),
            "plannedEndDate": date(2026, 3, 26),
            "implementingAgency": "DC Handicrafts",
            "sponsor": "Ministry of Textiles",
            "notes": "Two looms to be moved",
        }
    ]
    data = build_annual_plan_workbook(plan_year=2026, rows=rows)
    parsed = parse_annual_plan_workbook(data)
    assert parsed.planYear == 2026
    assert len(parsed.rows) == 1
    got = parsed.rows[0]
    for key, value in rows[0].items():
        assert getattr(got, key) == value, key


def test_two_rows_with_the_same_number_report_both_excel_rows_and_import_one():
    rows = [
        _row(workshopNo="DPW/2026/017", venue="A"),
        _row(workshopNo="dpw/2026/017 ", venue="B"),
    ]
    parsed = parse_annual_plan_workbook(_sheet_bytes(rows))
    assert len(parsed.rows) == 1
    assert parsed.rows[0].venue == "A"
    errors = _problems(parsed, "error")
    assert len(errors) == 1
    assert errors[0].row == 3
    assert "row 2" in errors[0].reason


def test_no_clip_cap_is_exceeded_by_anything_the_parser_stores():
    long = "अ" * 2_500
    parsed = parse_annual_plan_workbook(
        _sheet_bytes(
            [
                _row(
                    workshopNo=long,
                    plannedTitle=long,
                    craftName=long,
                    clusterName=long,
                    state=long,
                    district=long,
                    venue=long,
                    implementingAgency=long,
                    sponsor=long,
                    notes=long,
                )
            ]
        )
    )
    row = parsed.rows[0]
    for field_name, cap in _TEXT_CAPS.items():
        value = getattr(row, field_name)
        assert value is not None and len(value) <= cap, field_name
    clipped = [p for p in _problems(parsed, "warning") if "shortened" in p.reason]
    assert len(clipped) == len(_TEXT_CAPS), "one warning per clipped column, and none silent"


def test_the_ceiling_stops_the_read_and_says_so():
    rows = [_row(workshopNo=f"DPW/2026/{n:04d}") for n in range(MAX_PLAN_ROWS + 5)]
    parsed = parse_annual_plan_workbook(_sheet_bytes(rows))
    assert len(parsed.rows) == MAX_PLAN_ROWS
    errors = _problems(parsed, "error")
    assert len(errors) == 1
    assert str(MAX_PLAN_ROWS) in errors[0].reason


@pytest.mark.parametrize("typed", ["17", "1899", "2500"])
def test_a_plan_year_outside_the_bound_is_refused_with_the_number_in_the_sentence(typed: str):
    parsed = parse_annual_plan_workbook(
        _sheet_bytes([_row(workshopNo="DPW/2026/017")], details=[["Plan year", typed]])
    )
    assert parsed.planYear is None
    errors = _problems(parsed, "error")
    assert len(errors) == 1
    assert str(MIN_PLAN_YEAR) in errors[0].reason
    assert str(MAX_PLAN_YEAR) in errors[0].reason


@pytest.mark.parametrize("typed", ["2026-29", "2026-2030"])
def test_two_years_that_are_not_one_financial_year_are_refused(typed: str):
    parsed = parse_annual_plan_workbook(
        _sheet_bytes([_row(workshopNo="DPW/2026/017")], details=[["Plan year", typed]])
    )
    assert parsed.planYear is None
    assert len(_problems(parsed, "error")) == 1


def test_a_non_workbook_is_refused_by_its_magic_bytes_and_not_its_extension():
    ole2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 128
    with pytest.raises(AnnualPlanXlsxError) as excinfo:
        parse_annual_plan_workbook(ole2, filename="plan.xlsx")
    assert "older .xls format" in str(excinfo.value)
