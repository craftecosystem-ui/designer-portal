from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from app.services.artisan_xlsx import (
    _COLUMNS,
    MAX_ARTISANS,
    ArtisanDefaults,
    ArtisanXlsxError,
    build_artisan_pro_forma,
    parse_artisan_workbook,
)

AADHAAR_A = "223456789018"
AADHAAR_B = "323456789012"
AADHAAR_C = "423456789019"

AADHAAR_BAD_CHECKSUM = "223456789019"

DEFAULTS = ArtisanDefaults(
    state="Rajasthan", district="Jaipur", place="Bagru", craftName="Block printing"
)

_ORDER = [key for key, _label in _COLUMNS]


def row(**values: object) -> list[object]:
    return [values.get(key, "") for key in _ORDER]


def workbook_with(rows: list[list[object]], *, details: dict[str, str] | None = None) -> bytes:
    wb = load_workbook(BytesIO(build_artisan_pro_forma()))
    ws = wb["Artisans"]
    for r, line in enumerate(rows, start=2):
        for c, value in enumerate(line, start=1):
            ws.cell(row=r, column=c, value=value)
    if details:
        detail_sheet = wb["Details"]
        for label, value in details.items():
            for line in detail_sheet.iter_rows(min_row=1, max_row=20, max_col=1):
                if line[0].value == label:
                    detail_sheet.cell(row=line[0].row, column=2, value=value)
                    break
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def one_good_row(**overrides: object) -> list[object]:
    base: dict[str, object] = {
        "serialNo": 1,
        "name": "Ramesh Devi",
        "craftName": "Block printing",
        "place": "Bagru",
        "aadhaarNumber": AADHAAR_A,
        "dos": "Wash the cloth before printing",
        "donts": "Do not let the dye dry on the block",
        "state": "Rajasthan",
        "district": "Jaipur",
    }
    base.update(overrides)
    return row(**base)


def test_a_generated_pro_forma_parses_back_to_the_rows_typed_into_it():
    data = workbook_with(
        [
            one_good_row(
                localName="रमेश देवी",
                gender="F",
                dateOfBirth="1978-03-01",
                phone="9876543210",
                email="ramesh@example.org",
                address="Near the step well",
                village="Bagru Khurd",
                pincode="303007",
                pehchanCardAvailable="Yes",
                pehchanCardNumber="ab12-3456",
                experienceYears=22,
                experienceMonths=6,
                craftStartDate="2002-06-01",
                notes="Teaches at the cluster",
            )
        ]
    )
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    assert parsed.sheet == "Artisans"
    assert parsed.rowsRead == 1
    [artisan] = parsed.artisans
    assert artisan.row == 2
    assert artisan.name == "Ramesh Devi"
    assert artisan.aadhaarNumber == AADHAAR_A
    assert artisan.localName == "रमेश देवी"
    assert artisan.dateOfBirth == "1978-03-01"
    assert artisan.craftStartDate == "2002-06-01"
    assert artisan.pincode == "303007"
    assert artisan.pehchanCardAvailable is True
    assert artisan.pehchanCardNumber == "AB123456", "separators stripped and upper-cased"
    assert artisan.experienceYears == 22
    assert artisan.experienceMonths == 6
    assert artisan.serialNo == 1
    assert [p for p in parsed.problems if p.severity == "error"] == []


def test_renamed_reordered_and_pushed_down_columns_are_still_found():
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws["A1"] = "ARTISAN LIST — Bagru, winter 2026"
    headings = [
        "AADHAAR NO.",
        "Name of artisan",
        "craft_trade",
        "Native Place",
        "What to do",
        "What not to do",
        "State / UT",
        "Zilla",
    ]
    for c, heading in enumerate(headings, start=1):
        ws.cell(row=4, column=c, value=heading)
    for c, value in enumerate(
        [
            AADHAAR_A,
            "Ramesh Devi",
            "Block printing",
            "Bagru",
            "Wash",
            "No drying",
            "Rajasthan",
            "Jaipur",
        ],
        start=1,
    ):
        ws.cell(row=5, column=c, value=value)
    buffer = BytesIO()
    wb.save(buffer)

    parsed = parse_artisan_workbook(buffer.getvalue(), defaults=DEFAULTS)
    [artisan] = parsed.artisans
    assert artisan.row == 5, "the Excel row gutter number, not the position under the header"
    assert artisan.name == "Ramesh Devi"
    assert artisan.aadhaarNumber == AADHAAR_A
    assert artisan.craftName == "Block printing"
    assert artisan.state == "Rajasthan"
    assert artisan.district == "Jaipur"


def test_a_sheet_with_no_name_column_refuses_the_whole_file():
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "Remarks"
    ws["A2"] = "nothing here"
    buffer = BytesIO()
    wb.save(buffer)
    with pytest.raises(ArtisanXlsxError) as exc:
        parse_artisan_workbook(buffer.getvalue())
    assert "Artisan name" in str(exc.value)
    assert "pro-forma" in str(exc.value)


def test_an_unreadable_required_column_reports_the_row_and_imports_nothing_for_it():
    data = workbook_with(
        [
            one_good_row(),
            one_good_row(name="Sita Bai", aadhaarNumber=AADHAAR_B, dos=""),
            one_good_row(name="", aadhaarNumber=AADHAAR_C),
        ]
    )
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    assert parsed.rowsRead == 3
    assert [a.name for a in parsed.artisans] == ["Ramesh Devi"]
    errors = {p.row: p.reason for p in parsed.problems if p.severity == "error"}
    assert set(errors) == {3, 4}
    assert "Do's" in errors[3]
    assert "no artisan name" in errors[4]


def test_a_state_that_is_not_on_the_list_is_refused_rather_than_stored():
    data = workbook_with([one_good_row(state="Atlantis")])
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    assert any(p.severity == "error" and "Atlantis" in (p.value or "") for p in parsed.problems)


def test_a_file_of_more_than_max_artisans_rows_is_capped_and_says_so():
    rows = [
        one_good_row(name=f"Artisan {n}", aadhaarNumber=f"2234567890{n:02d}")
        for n in range(MAX_ARTISANS + 3)
    ]
    parsed = parse_artisan_workbook(workbook_with(rows), defaults=DEFAULTS)
    assert len(parsed.artisans) <= MAX_ARTISANS
    over = [p for p in parsed.problems if p.severity == "error" and str(MAX_ARTISANS) in p.reason]
    assert over, "the rows past the ceiling must say why they were not imported"


def test_an_aadhaar_that_fails_its_checksum_is_reported_with_its_row_number():
    data = workbook_with([one_good_row(aadhaarNumber=AADHAAR_BAD_CHECKSUM)])
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    [problem] = [p for p in parsed.problems if p.severity == "error"]
    assert problem.row == 2
    assert "fails its checksum" in problem.reason, "aadhaar_error's own sentence, verbatim"
    assert parsed.artisans == []


def test_a_reported_aadhaar_is_masked():
    data = workbook_with([one_good_row(aadhaarNumber=AADHAAR_BAD_CHECKSUM)])
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    [problem] = [p for p in parsed.problems if p.severity == "error"]
    assert problem.value is not None and problem.value.startswith("XXXX XXXX")
    assert AADHAAR_BAD_CHECKSUM not in str(parsed.payload())
    assert AADHAAR_BAD_CHECKSUM[:8] not in str(parsed.payload())


def test_a_masked_aadhaar_in_the_upload_is_refused():
    data = workbook_with([one_good_row(aadhaarNumber="XXXX XXXX 9012")])
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    [problem] = [p for p in parsed.problems if p.severity == "error"]
    assert "masked" in problem.reason
    assert parsed.artisans == []


@pytest.mark.parametrize("flag", ["", "No", "Yes"])
def test_a_pehchan_mask_in_the_upload_is_refused(flag):
    data = workbook_with(
        [one_good_row(pehchanCardAvailable=flag, pehchanCardNumber="XXXX XXXX 3456")]
    )
    parsed = parse_artisan_workbook(data, defaults=DEFAULTS)
    errors = [p for p in parsed.problems if p.severity == "error"]
    assert errors and "masked" in errors[0].reason
    assert errors[0].value is None, "a masked card number is not echoed back either"
    assert parsed.artisans == [], (
        "the row was kept after being called an error, which is the third outcome _read_rows' "
        "docstring says does not exist — and it is what makes artisan_import's "
        "created + matched + linked + refused == rowsRead assertion fail"
    )


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"state": "Tamil Nady"}, "state"),
        ({"craftName": ""}, "craft"),
        ({"pehchanCardNumber": "XXXX XXXX 3456"}, "masked"),
    ],
)
def test_a_row_that_produced_an_error_never_becomes_an_artisan(overrides, expected):
    defaults = DEFAULTS if "craftName" not in overrides else ArtisanDefaults(
        state="Rajasthan", district="Jaipur", place="Bagru", craftName=""
    )
    parsed = parse_artisan_workbook(workbook_with([one_good_row(**overrides)]), defaults=defaults)

    assert parsed.rowsRead == 1
    errors = [p for p in parsed.problems if p.severity == "error"]
    assert errors, f"no error was filed for the {expected} case, so this test proves nothing"
    assert parsed.artisans == [], (
        f"the {expected} row was kept after being refused. The report then counts it in BOTH "
        f"artisansCreated and rowsRefused, and the ledger an officer reads months later to answer "
        f"'where did these artisans come from' is permanently wrong about it."
    )


def test_the_refused_rows_error_count_matches_the_rows_the_importer_will_call_refused():
    rows = [
        one_good_row(serialNo=1),
        one_good_row(serialNo=2, name="Sita Bai", aadhaarNumber=AADHAAR_B, state="Tamil Nady"),
        one_good_row(serialNo=3, name="Latha", aadhaarNumber=AADHAAR_C),
    ]
    parsed = parse_artisan_workbook(workbook_with(rows), defaults=DEFAULTS)

    refused = {p.row for p in parsed.problems if p.severity == "error" and p.row is not None}
    assert parsed.rowsRead == 3
    assert len(parsed.artisans) == 2
    assert len(refused) == 1
    assert len(parsed.artisans) + len(refused) == parsed.rowsRead
