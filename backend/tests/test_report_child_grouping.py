

import app.services.stage_definitions  # noqa: F401  - installs the registry
from app.services.report_builder import WorkshopData, build_report
from app.services.report_model import (
    HeadingBlock,
    ImageRef,
    ReportMeta,
    TableBlock,
    runs_text,
)


def _meta() -> ReportMeta:
    return ReportMeta(title="Workshop", subtitle="Cluster",
                      generated_at="2026-08-07T00:00:00Z")


def _resolver(media_id: str) -> ImageRef:
    return ImageRef(source=media_id, width_px=800, height_px=600, mime_type="image/jpeg")


def _build(data: WorkshopData, template_id: str = "DETAILED_TECHNICAL"):
    document, _warnings = build_report(data, template_id, _resolver, meta=_meta())
    return document


def _costing_data() -> WorkshopData:
    return WorkshopData(
        workshop_id="w1",
        title="Workshop",
        collections={
            "FINAL_PROTOTYPE_DOCUMENTATION": {
                "finalProduct": [
                    {"_entryId": "fp1", "name": "Sambalpuri stole"},
                    {"_entryId": "fp2", "name": "Ikat cushion cover"},
                ],
            },
            "COSTING_MARKET_LINKAGE": {
                "costSheet": [
                    {"_entryId": "cs1", "productRef": "fp1", "totalCost": 1200,
                     "expectedPrice": 1800},
                    {"_entryId": "cs2", "productRef": "fp2", "totalCost": 640,
                     "expectedPrice": 900},
                ],
                "costMaterialLine": [
                    {"_entryId": "m1", "costSheetRef": "cs1", "item": "Tussar yarn",
                     "quantity": 3, "unit": "kg", "rate": 250, "amount": 750},
                    {"_entryId": "m2", "costSheetRef": "cs2", "item": "Cotton yarn",
                     "quantity": 2, "unit": "kg", "rate": 120, "amount": 240},
                    {"_entryId": "m3", "costSheetRef": "cs1", "item": "Natural dye",
                     "quantity": 1, "unit": "kg", "rate": 200, "amount": 200},
                    {"_entryId": "m4", "costSheetRef": "", "item": "Zari thread",
                     "quantity": 1, "unit": "m", "rate": 90, "amount": 90},
                    {"_entryId": "m5", "costSheetRef": "cmsdeletedsheet0001",
                     "item": "Lining cloth", "quantity": 1, "unit": "m", "rate": 60,
                     "amount": 60},
                ],
                "costLabourLine": [
                    {"_entryId": "l1", "costSheetRef": "cs2", "task": "Weaving",
                     "persons": 1, "days": 4, "rate": 400, "amount": 1600},
                    {"_entryId": "l2", "costSheetRef": "cs1", "task": "Dyeing",
                     "persons": 2, "days": 1, "rate": 350, "amount": 700},
                ],
                "buyerLink": [
                    {"_entryId": "b1", "buyerName": "Tantuja", "contact": "9",
                     "interest": "Bulk order"},
                ],
            },
        },
    )


def _under(document, heading: str, cells) -> list[tuple[str, list[str]]]:
    blocks = [b for b in document.blocks if isinstance(b, (HeadingBlock, TableBlock))]
    start = next(i for i, b in enumerate(blocks)
                 if isinstance(b, HeadingBlock) and runs_text(b.runs) == heading)
    level = blocks[start].level
    out: list[tuple[str, list[str]]] = []
    for block in blocks[start + 1:]:
        if isinstance(block, HeadingBlock):
            if block.level <= level:
                break
            if block.level == level + 1:
                out.append((runs_text(block.runs), []))
            elif out:
                out[-1][1].append(runs_text(block.runs))
        elif out:
            out[-1][1].extend(cells(row) for row in block.rows)
    return out


def _groups(document, heading: str) -> list[tuple[str, list[str]]]:
    return _under(document, heading, lambda row: runs_text(row[0]))


def test_no_group_carries_a_line_belonging_to_another_sheet():
    document = _build(_costing_data())
    for caption, owned in (
        ("Material cost lines", {"Sambalpuri stole": {"Tussar yarn", "Natural dye"},
                                 "Ikat cushion cover": {"Cotton yarn"}}),
        ("Labour cost lines", {"Sambalpuri stole": {"Dyeing"},
                               "Ikat cushion cover": {"Weaving"}}),
    ):
        for name, lines in _groups(document, caption):
            if name in owned:
                assert set(lines) == owned[name], f"{caption}: {name} carried {lines}"


def test_every_line_that_was_recorded_is_still_printed_exactly_once():
    document = _build(_costing_data())
    printed = [label for _name, lines in _groups(document, "Material cost lines")
               for label in lines]
    assert sorted(printed) == [
        "Cotton yarn", "Lining cloth", "Natural dye", "Tussar yarn", "Zari thread",
    ]
