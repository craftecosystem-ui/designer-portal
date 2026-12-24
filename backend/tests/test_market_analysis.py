
from app.services.market_analysis import (
    analyse,
)


def test_analyse_on_an_empty_workshop_says_nothing_rather_than_failing():
    findings = analyse(responses=[], competitors=[], bands=[], swot=[])
    assert findings.observations == 0
    assert findings.respondent_prices is None
    assert findings.cautions == []
    assert findings.unsupported_swot == []
