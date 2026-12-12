from __future__ import annotations

import json
import pathlib
import re

import pytest

from tests.test_questionnaire_form_contract import (
    _strip_kotlin_comments,
    _strip_ts_comments,
)

_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTRACT_PATH = _ROOT / "shared" / "record-save-contract.json"
def contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def read(rel: str) -> str:
    path = _ROOT / rel
    assert path.exists(), (
        f"{CONTRACT_PATH.name} names {rel}, which is not in the tree. Every path in the contract is "
        "a file this test opens; a renamed or deleted file is a change to the contract."
    )
    source = path.read_text(encoding="utf-8")
    if path.suffix in (".ts", ".tsx"):
        return _strip_ts_comments(source)
    if path.suffix == ".kt":
        return _strip_kotlin_comments(source)
    return source


def web_records(spec: dict) -> list[dict]:
    return [record for record in spec["records"] if record.get("web")]


def test_no_record_creating_route_exists_under_design_workshops():
    source = (_ROOT / "backend" / "app" / "api" / "routes" / "design_workshops.py").read_text(
        encoding="utf-8"
    )
    nouns = {"artisans", "products", "tools", "processes", "interviews", "records"}
    for match in re.finditer(r'@router\.(post|patch|put)\("([^"]*)"', source):
        segments = [part for part in match.group(2).split("/") if part and not part.startswith("{")]
        clash = nouns.intersection(segments)
        assert not clash, (
            f'design_workshops.py declares `@router.{match.group(1)}("{match.group(2)}")`, which '
            f"looks like a second way to write a record ({', '.join(sorted(clash))}). R7 is one "
            "save path: a record made inside a design workshop goes to the same route as one made "
            "from its own page. If this route is genuinely something else, name it something that "
            "is not a record noun and say so here."
        )


def test_the_routing_of_an_existing_record_is_pinned_by_its_stored_columns():
    spec = contract()
    pinned = spec["destinationRule"]["existingRecordIsPinned"]

    web = read(pinned["web"]["file"])
    assert f"export function {pinned['web']['symbol']}" in web, (
        f"{pinned['web']['file']} no longer exports `{pinned['web']['symbol']}`, which is how an "
        "edit's type box learns the routing the record already has."
    )
    assert "isEdit" in web, f"{pinned['web']['file']} no longer knows whether it is on an edit."

    android = read(pinned["android"]["file"])
    assert f"fun {pinned['android']['symbol']}" in android, (
        f"{pinned['android']['file']} no longer declares `{pinned['android']['symbol']}`."
    )

    for record in web_records(spec):
        if record["web"]["update"] is None:
            continue
        source = read(record["web"]["form"])
        assert "initialDesignWorkshopId" in source and "isEdit" in source, (
            f"{record['web']['form']} no longer hands the picker the record's stored design "
            "workshop and its edit flag. Without both, an edit re-runs the create-time default over "
            "a filed record."
        )


def test_the_contract_is_internally_consistent():
    spec = contract()
    keys = [record["key"] for record in spec["records"]]
    assert len(keys) == len(set(keys)), f"{CONTRACT_PATH.name} declares a record key twice: {keys}"

    for record in spec["records"]:
        assert record["columns"] == ["workshopId", "designWorkshopId"], (
            f"{CONTRACT_PATH.name} gives “{record['key']}” the columns {record['columns']}. R1 "
            "keeps both tables and both nullable foreign keys on every record that has them; a "
            "record with one column is not a two-dropdown form and belongs in "
            "`declaredDifferences`, not here."
        )
        assert record["android"]["form"], f"{record['key']} names no android form"
        if record["web"] is None:
            assert record.get("webRetired"), f"{record['key']} has no web form and does not say why"
        else:
            assert record["web"]["form"], f"{record['key']} names no web form"

    for row in spec["declaredDifferences"]["rows"]:
        assert row.get("stillTrue") and row.get("why") and row.get("id"), (
            f"the declaredDifferences row {row.get('id')!r} is missing `stillTrue`, `why` or `id`. "
            "A licensed difference with no measurement behind it cannot be asserted, and one with "
            "no reason beside it is not a licence."
        )

    forms = {record["web"]["form"] for record in web_records(spec)}
    declared = set(spec["workshopControls"]["web"]["forms"])
    assert forms == declared, (
        f"{CONTRACT_PATH.name} declares {len(forms)} records and {len(declared)} web forms carrying "
        "the picker, and they are not the same set:\n"
        f"    records only: {sorted(forms - declared)}\n"
        f"    controls only: {sorted(declared - forms)}\n"
        "Every record with both columns draws the two-box picker, and nothing else does."
    )


if __name__ == "__main__":  # pragma: no cover - convenience
    raise SystemExit(pytest.main([__file__, "-q"]))
