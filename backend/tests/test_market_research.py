import pytest

from app.ai_features import market_research as mr
from app.ai_features.errors import ProvenanceViolation
from app.ai_features.settings import build_settings
from app.ai_features.types import (
    RETRIEVED_SOURCE,
    RawListing,
    ResearchBrief,
    ResearchResult,
)
from app.services import market_analysis as ma

SETTINGS = build_settings({})

def _listing(
    name: str,
    price: str,
    *,
    seller: str = "A Shop",
    url: str = "",
    provider: str = "local_catalogue",
    query: str = "ikat stole",
    when: str = "2026-08-08T00:00:00+00:00",
    currency_hint: str = "",
) -> RawListing:
    return RawListing(
        name=name,
        seller=seller,
        price_text=price,
        url=url,
        provider=provider,
        query=query,
        retrieved_at=when,
        currency_hint=currency_hint,
    )


BRIEF = ResearchBrief(keyword="sambalpuri ikat stole", craft="handloom", category="stole")


def _result(prices: list[str], **kwargs) -> ResearchResult:
    listings = [
        _listing(f"Sambalpuri ikat stole {index}", price, url=f"https://x.invalid/p/{index}")
        for index, price in enumerate(prices)
    ]
    return mr.consolidate(
        listings, brief=BRIEF, provider="local_catalogue", queries=("sambalpuri ikat stole",),
        settings=SETTINGS, retrieved_at="2026-08-08T09:00:00+00:00", **kwargs
    )


def test_a_retrieved_price_is_never_counted_as_a_respondents() -> None:
    retrieved = mr.to_price_observations(_result(["₹800", "₹950", "₹1,200"]))
    assert {o.source for o in retrieved} == {RETRIEVED_SOURCE}
    assert RETRIEVED_SOURCE not in ("RESPONDENT", "COMPETITOR")

    surveyed = ma.collect_observations(
        [{"priceExpectation": "700", "respondentName": "A"}],
        [{"name": "Rival stole", "price": "1500", "category": "stole"}],
    )
    mixed = surveyed + retrieved
    assert len([o for o in mixed if o.source == "RESPONDENT"]) == 1
    assert len([o for o in mixed if o.source == "COMPETITOR"]) == 1


def test_feeding_a_retrieved_price_into_a_surveyed_computation_raises() -> None:
    mixed = ma.collect_observations([{"priceExpectation": "700"}], []) + mr.to_price_observations(
        _result(["₹800"])
    )
    with pytest.raises(ProvenanceViolation) as caught:
        mr.assert_surveyed(mixed, where="the respondent price distribution")
    assert caught.value.offending
    assert "surveyed_only" in (caught.value.remediation or "")
    assert caught.value.as_dict()["code"] == "provenance_violation"


@pytest.fixture(autouse=True)
def _clear_throttle():
    from app.ai_features.runtime import reset_throttle_cache

    reset_throttle_cache()
    yield
    reset_throttle_cache()
