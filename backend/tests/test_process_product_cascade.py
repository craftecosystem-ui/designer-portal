from types import SimpleNamespace

import pytest

import app.services.stage_definitions  # noqa: F401
from app.services import design_workshops as dw
from app.services.stage_schema import REF_SCOPE_WORKSHOP

WORKSHOP = "wsp_1"
PRODUCT_A = "prd_a"
PRODUCT_B = "prd_b"


def _process(pid: str, name: str, product_id: str, product_name: str, workshop_id=WORKSHOP):
    return SimpleNamespace(
        id=pid, name=name, notes=None, preProcessAvailable=False, recordedAt=None,
        status="APPROVED", workshopId=workshop_id, productId=product_id,
        product=SimpleNamespace(productName=product_name), steps=[],
    )


WORLD = [
    _process("prc_1", "Tying", PRODUCT_A, "Sambalpuri saree"),
    _process("prc_2", "Dyeing", PRODUCT_A, "Sambalpuri saree"),
    _process("prc_3", "Washing", PRODUCT_A, "Sambalpuri saree"),
    _process("prc_4", "Weaving", PRODUCT_A, "Sambalpuri saree"),
    _process("prc_9", "Block printing", PRODUCT_B, "Cotton stole"),
]


class _ProcessDelegate:
    def __init__(self, calls):
        self._calls = calls

    async def find_many(self, where=None, order=None, take=None, include=None):
        clauses = list((where or {}).get("AND", []))
        self._calls.append({"where": where, "order": order, "take": take, "include": include})
        rows = list(WORLD)
        for clause in clauses:
            for column, wanted in clause.items():
                assert column in {"workshopId", "productId"}, (
                    f"reference_options built a clause this fake does not model: {clause!r}"
                )
                rows = [r for r in rows if getattr(r, column, None) == wanted]
        if order:
            (column, direction), = order.items()
            rows.sort(key=lambda r: str(getattr(r, column, "") or ""),
                      reverse=direction == "desc")
        return rows[: take] if take else rows


class _Db:
    def __init__(self, calls):
        self._calls = calls

    def __getattr__(self, name):
        assert name == "process", f"the cascade queried an unexpected delegate: {name}"
        return _ProcessDelegate(self._calls)


@pytest.fixture
def calls(monkeypatch):
    seen: list[dict] = []
    monkeypatch.setattr(dw, "db", _Db(seen))

    async def _all_readable(_viewer):
        return {}

    monkeypatch.setattr(dw, "viewable_where", _all_readable)
    return seen


RECORD = SimpleNamespace(id="dw_1", workshopId=WORKSHOP)


async def _options(calls, **kw):
    return await dw.reference_options(RECORD, "Process", scope=REF_SCOPE_WORKSHOP, **kw)


async def test_the_process_list_holds_only_the_chosen_products_processes(calls):
    payload = await _options(calls, filter_by=PRODUCT_A)
    assert payload["filtered"] is True
    assert payload["scopedToWorkshop"] is True
    assert [o["label"] for o in payload["options"]] == ["Dyeing", "Tying", "Washing", "Weaving"]


async def test_a_process_belonging_to_another_product_is_not_offered(calls):
    payload = await _options(calls, filter_by=PRODUCT_A)
    assert "Block printing" not in [o["label"] for o in payload["options"]]

    other = await _options(calls, filter_by=PRODUCT_B)
    assert [o["label"] for o in other["options"]] == ["Block printing"]
