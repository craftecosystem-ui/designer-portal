
import pytest

from app.services.cost_integrity import (
    analyse_cost_integrity,
)


def sheet(entry_id="sheet-1", **overrides):
    row = {
        "_entryId": entry_id,
        "productRef": "product-1",
        "materialCost": "1650.00",
        "labourCost": "900.00",
        "expectedPrice": "3500.00",
    }
    row.update(overrides)
    return row


def material(sheet_id="sheet-1", item="Tussar yarn", quantity="2", rate="825.00", **overrides):
    row = {
        "costSheetRef": sheet_id,
        "item": item,
        "quantity": quantity,
        "unit": "kg",
        "rate": rate,
        "amount": f"{float(quantity) * float(rate):.2f}",
    }
    row.update(overrides)
    return row


def labour(sheet_id="sheet-1", task="Weaving", persons="2", days="3", rate="150.00", **overrides):
    row = {
        "costSheetRef": sheet_id,
        "task": task,
        "persons": persons,
        "days": days,
        "rate": rate,
        "amount": f"{float(persons) * float(days) * float(rate):.2f}",
    }
    row.update(overrides)
    return row


def analyse(sheets=None, materials=None, labours=None, labels=None):
    return analyse_cost_integrity(
        sheets=sheets if sheets is not None else [],
        material_lines=materials if materials is not None else [],
        labour_lines=labours if labours is not None else [],
        labels=labels,
    )


def check_of(findings, key, index=0):
    sheet_findings = findings.sheets[index]
    found = next((c for c in sheet_findings.checks if c.key == key), None)
    assert found is not None, f"no {key} check was produced"
    return found


def test_a_mistyped_subtotal_is_reported_with_both_numbers_and_the_gap():
    findings = analyse(
        [sheet(materialCost="1560.00")],
        [material(rate="825.00", quantity="2")],
    )
    check = check_of(findings, "materialCost")
    assert check.verdict == "MISMATCH"
    assert check.declared == 1560.0
    assert check.computed == 1650.0
    assert check.difference == pytest.approx(-90.0)
    assert "1,560.00" in check.message
    assert "1,650.00" in check.message
    assert "90.00" in check.message
    assert findings.warnings


def test_a_correct_workshop_produces_no_warnings_at_all():
    findings = analyse(
        [sheet("a", materialCost="1650.00", labourCost="900.00", totalCost="2550.00",
               expectedPrice="3500.00")],
        [material("a", rate="825.00", quantity="2")],
        [labour("a", persons="2", days="3", rate="150.00")],
    )
    assert findings.warnings == []
    assert findings.mismatches == []
    assert findings.sheets[0].margin.verdict == "COMPUTED"
