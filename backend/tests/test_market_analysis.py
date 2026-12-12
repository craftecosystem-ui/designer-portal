
from app.services.market_analysis import (
    analyse,
)


def _survey(n: int, start: float = 400.0, step: float = 50.0, group: str = "CONSUMER"):
    return [
        {
            "respondentName": f"R{i}",
            "respondentGroup": group,
            "priceExpectation": f"{start + i * step:.2f}",
            "response": "The colours are dull and the price is high",
            "productsDiscussed": ["stole", "dupatta"],
        }
        for i in range(n)
    ]


def test_analyse_joins_every_part_and_reports_the_sample_it_used():
    findings = analyse(
        responses=_survey(10),
        competitors=[{"name": "Mill stole", "category": "", "price": "1500"}],
        bands=[{"category": "", "lowPrice": "400", "highPrice": "900"}],
        swot=[{"kind": "WEAKNESS", "point": "Colours are dull"}],
    )
    assert findings.observations == 11
    assert findings.respondent_prices is not None and findings.respondent_prices.count == 10
    assert findings.competitor_prices is not None and findings.competitor_prices.count == 1
    assert findings.bands[0].verdict in {"SOUND", "NARROW", "LOW", "HIGH"}
    assert findings.swot[0].supported is True
    assert findings.clusters


def test_analyse_on_an_empty_workshop_says_nothing_rather_than_failing():
    findings = analyse(responses=[], competitors=[], bands=[], swot=[])
    assert findings.observations == 0
    assert findings.respondent_prices is None
    assert findings.cautions == []
    assert findings.unsupported_swot == []
