from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from app.services import sanction_import, sanction_orders
from app.services.sanction_import import REFUSED
from app.services.sanction_orders import Refusal, StandingVerdict
from app.services.sanction_orders_xlsx import ParsedSanctionRow, ParsedSanctionSheet

REAL_STANDING_VERDICT = sanction_orders.designer_standing_verdict


class Officer:
    id = "officer-1"
    name = "A. K. Officer"
    email = "officer@ministry.gov.in"
    role = "ASSISTANT_DIRECTOR"


def parsed_row(
    *,
    row: int = 2,
    no: str = "SO/2026/42",
    names: list[str] | None = None,
    emails: list[str] | None = None,
    when: date | None = date(2026, 4, 3),
    amount: Decimal | None = Decimal("450000.00"),
) -> ParsedSanctionRow:
    return ParsedSanctionRow(
        sheetRow=row,
        sanctionOrderNo=no,
        sanctionOrderKey=no.replace("/", "").replace("-", "").upper(),
        sanctionOrderDate=when,
        sanctionAmount=amount,
        designerNames=list(names or []),
        designerEmails=list(emails or []),
    )


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch):
    state: dict[str, Any] = {
        "accounts": {},
        "roster": {},
        "taken": {},
        "refusals": {},
    }

    def canonical(address: str) -> str:
        from app.services.designers import canonical_email

        return canonical_email(address)

    async def fake_standing(address: str, *, officer: Any) -> StandingVerdict:
        key = canonical(address)
        refusal = state["refusals"].get(key)
        return StandingVerdict(
            keys=[address.lower(), key],
            canonical=key,
            allowListRow=None,
            user=None if refusal else state["accounts"].get(key),
            refusal=refusal,
        )

    async def fake_duplicate(order_key: str) -> str | None:
        return state["taken"].get(order_key)

    class FakeRoster:
        async def find_first(self, *, where: dict[str, Any]) -> Any:
            wanted = where.get("email", {})
            keys = wanted.get("in", []) if isinstance(wanted, dict) else [wanted]
            for key in keys:
                row = state["roster"].get(canonical(key))
                if row is not None:
                    return row
            return None

        async def find_many(self, *, where: dict[str, Any], take: int = 0) -> list[Any]:
            names = [
                str(clause["fullName"]["equals"]).casefold() for clause in where.get("OR", [])
            ]
            return [
                row
                for row in state["roster"].values()
                if row.isActive and (row.fullName or "").casefold() in names
            ]

    class FakeImports:
        def __init__(self) -> None:
            self.written: list[dict[str, Any]] = []

        async def create(self, *, data: dict[str, Any]) -> Any:
            self.written.append(data)
            return type("Row", (), {"id": "import-1"})()

    class FakeDb:
        designerroster = FakeRoster()
        sanctionorderimport = FakeImports()

    monkeypatch.setattr(sanction_import, "db", FakeDb)
    monkeypatch.setattr(sanction_orders, "designer_standing_verdict", fake_standing)
    monkeypatch.setattr(sanction_orders, "duplicate_reason", fake_duplicate)
    state["db"] = FakeDb
    return state


async def review(world: dict[str, Any], *rows: ParsedSanctionRow) -> dict[str, Any]:
    sheet = ParsedSanctionSheet(sheet="Sanction orders", sourceFilename="orders.xlsx")
    sheet.rows = list(rows)
    return await sanction_import.review_sheet(sheet, officer=Officer())


def only(answer: dict[str, Any]) -> dict[str, Any]:
    found = [*answer["ready"], *answer["needsReview"], *answer["refused"]]
    assert len(found) == 1, answer
    return found[0]


async def test_both_cells_empty_is_refused_and_never_offered_for_confirmation(world):
    answer = await review(world, parsed_row(names=[], emails=[]))
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert "names no designer at all" in row["reason"]
    assert row["questions"] == []


async def test_a_number_already_in_the_register_is_refused_in_the_registers_own_words(world):
    world["taken"]["SO202642"] = "Sanction order SO/2026/42 is already recorded. It opened ..."
    answer = await review(world, parsed_row(names=["Ramesh"], emails=["r@gmail.com"]))
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert row["reason"] == world["taken"]["SO202642"]


@pytest.mark.parametrize(
    "sentence",
    [
        sanction_orders.SANCTION_EMPANELMENT_ENDED,
        sanction_orders.SANCTION_SELF_NAMED,
        sanction_orders.SANCTION_ADDRESS_BARRED.format(state="suspended"),
        sanction_orders.SANCTION_AMBIGUOUS_ACCOUNTS.format(addresses="a@x.com, b@x.com"),
    ],
)
async def test_a_standing_refusal_refuses_the_row_and_asks_nothing(world, sentence: str):
    world["refusals"]["rkumar@gmail.com"] = Refusal(422, sentence)
    answer = await review(world, parsed_row(names=["Ramesh"], emails=["r.kumar@gmail.com"]))
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert row["reason"] == sentence
    assert row["questions"] == []


@pytest.mark.parametrize(
    "spelling",
    ["new.master@gmail.com", "newmaster@gmail.com", "New.Master+sheet@googlemail.com"],
)
async def test_the_master_admins_mailbox_is_refused_by_the_real_verdict_and_never_confirmed(
    world, monkeypatch, spelling
):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "master_admin_email", "new.master@gmail.com")
    monkeypatch.setattr(sanction_orders, "designer_standing_verdict", REAL_STANDING_VERDICT)
    answer = await review(world, parsed_row(names=["Somebody Else"], emails=[spelling]))
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert row["reason"] == sanction_orders.SANCTION_MASTER_MAILBOX
    assert row["questions"] == []
    assert answer["ready"] == [] and answer["needsReview"] == []


@pytest.mark.parametrize(
    ("kwargs", "word"),
    [({"when": None}, "no date"), ({"amount": None}, "no amount")],
)
async def test_an_order_with_no_date_or_no_amount_is_refused(world, kwargs, word):
    answer = await review(
        world, parsed_row(names=["Ramesh"], emails=["r@gmail.com"], **kwargs)
    )
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert word in row["reason"]


async def test_a_team_longer_than_the_cap_is_refused_with_the_number_in_the_sentence(world):
    from app.schemas.sanction_orders import MAX_SANCTION_DESIGNERS

    count = MAX_SANCTION_DESIGNERS + 1
    answer = await review(
        world,
        parsed_row(
            names=[f"N{i}" for i in range(count)],
            emails=[f"n{i}@gmail.com" for i in range(count)],
        ),
    )
    row = only(answer)
    assert row["verdict"] == REFUSED
    assert str(MAX_SANCTION_DESIGNERS) in row["reason"]


async def test_the_preview_writes_nothing(world):
    await review(world, parsed_row(names=["Ramesh"], emails=["r@gmail.com"]))
    assert world["db"].sanctionorderimport.written == []


def confirm_body(**over: Any):
    from app.schemas.sanction_orders import SanctionImportConfirm

    base: dict[str, Any] = {
        "sheet": "Sanction orders",
        "sourceFilename": "orders.xlsx",
        "rowsRead": 1,
        "rows": [
            {
                "sheetRow": 2,
                "action": "record",
                "sanctionOrderNo": "SO/2026/42",
                "sanctionOrderDate": "2026-04-03",
                "sanctionAmount": "450000.00",
                "notes": None,
                "designers": [
                    {"name": "Kavita Rao", "email": "kavita@gmail.com"},
                    {"name": "Anil Shah", "email": "anil@gmail.com"},
                ],
            }
        ],
    }
    base.update(over)
    return SanctionImportConfirm(**base)


async def test_a_refused_row_does_not_cost_the_rows_around_it(world, monkeypatch):
    from fastapi import HTTPException

    calls: list[str] = []

    async def fake_create(payload: Any, officer: Any) -> dict[str, Any]:
        calls.append(payload.sanctionOrderNo)
        if payload.sanctionOrderNo == "SO/2":
            raise HTTPException(status_code=422, detail="that empanelment has been ended")
        return {
            "sanctionOrder": {
                "id": "s-" + payload.sanctionOrderNo,
                "sanctionOrderNo": payload.sanctionOrderNo,
                "designWorkshopId": "w-" + payload.sanctionOrderNo,
                "designers": [{"designerUserId": "u1", "accountCreated": True}],
            }
        }

    monkeypatch.setattr(sanction_orders, "create_from_sanction", fake_create)

    rows = []
    for index, no in enumerate(("SO/1", "SO/2", "SO/3"), start=2):
        row = confirm_body().rows[0].model_copy(update={"sanctionOrderNo": no, "sheetRow": index})
        rows.append(row)
    body = confirm_body(rowsRead=3)
    body = body.model_copy(update={"rows": rows})

    report = await sanction_import.apply_confirmed_rows(body, Officer())
    assert calls == ["SO/1", "SO/2", "SO/3"]
    assert report["recorded"] == 2
    assert report["refused"] == 1
    assert report["skipped"] == 0
    assert report["rowsRead"] == 3
    assert report["recorded"] + report["skipped"] + report["refused"] == report["rowsRead"]
    verbatim = [p for p in report["problems"] if p["row"] == 3]
    assert verbatim[0]["reason"] == "that empanelment has been ended"
    assert verbatim[0]["severity"] == "error"


async def test_a_skipped_row_is_counted_and_named_and_never_silently_dropped(world, monkeypatch):
    async def fake_create(payload: Any, officer: Any) -> dict[str, Any]:  # pragma: no cover
        raise AssertionError("a skipped row must not reach the create door")

    monkeypatch.setattr(sanction_orders, "create_from_sanction", fake_create)
    body = confirm_body()
    body = body.model_copy(
        update={"rows": [body.rows[0].model_copy(update={"action": "skip"})]}
    )
    report = await sanction_import.apply_confirmed_rows(body, Officer())
    assert report["skipped"] == 1
    assert report["recorded"] == 0
    assert any(p["row"] == 2 and "chose to leave it out" in p["reason"] for p in report["problems"])


async def test_the_ledger_row_records_the_upload_and_never_fails_the_import(world, monkeypatch):
    async def fake_create(payload: Any, officer: Any) -> dict[str, Any]:
        return {
            "sanctionOrder": {
                "id": "s1",
                "sanctionOrderNo": payload.sanctionOrderNo,
                "designWorkshopId": "w1",
                "designers": [],
            }
        }

    monkeypatch.setattr(sanction_orders, "create_from_sanction", fake_create)
    report = await sanction_import.apply_confirmed_rows(confirm_body(), Officer())
    assert report["importId"] == "import-1"
    written = world["db"].sanctionorderimport.written[0]
    assert written["sourceFilename"] == "orders.xlsx"
    assert written["recorded"] == 1
    assert written["uploadedById"] == "officer-1"

    class Exploding:
        async def create(self, *, data: dict[str, Any]) -> Any:
            raise RuntimeError("the ledger table is gone")

    world["db"].sanctionorderimport = Exploding()
    survived = await sanction_import.apply_confirmed_rows(confirm_body(), Officer())
    assert survived["importId"] is None
    assert survived["recorded"] == 1
