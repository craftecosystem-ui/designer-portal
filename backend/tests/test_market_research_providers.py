import importlib.machinery
import json
import sys
from pathlib import Path
from typing import Self

import pytest

from app.ai_features.errors import (
    ProviderFailed,
)
from app.ai_features.market_research import research_market
from app.ai_features.probe import capability_status
from app.ai_features.settings import build_settings
from app.ai_features.types import Capability, ResearchBrief

ALL_OFF = build_settings({})
BRIEF = ResearchBrief(keyword="sambalpuri ikat stole", craft="handloom", category="stole")

class _StubResponse:
    def __init__(self, status_code: int, headers: dict, body: bytes) -> None:
        self.status_code = status_code
        self.headers = headers
        self._body = body

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> bool:
        return False

    def iter_content(self, chunk_size: int = 8192):
        for start in range(0, len(self._body), chunk_size):
            yield self._body[start:start + chunk_size]


def _json_response(payload, status: int = 200) -> _StubResponse:
    return _StubResponse(
        status, {"Content-Type": "application/json"}, json.dumps(payload).encode("utf-8")
    )


class _StubRequests:
    class RequestException(Exception):
        pass

    class Timeout(RequestException):
        pass

    def __init__(self, responses) -> None:
        self.responses = responses if isinstance(responses, list) else None
        self.single = None if isinstance(responses, list) else responses
        self.calls: list[dict] = []
        self.__spec__ = importlib.machinery.ModuleSpec("requests", None)

    def request(self, method: str, url: str, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        answer = self.single if self.responses is None else (
            self.responses.pop(0) if self.responses else _json_response({"shopping": []})
        )
        if isinstance(answer, Exception):
            raise answer
        return answer

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)


@pytest.fixture
def stub_requests(monkeypatch: pytest.MonkeyPatch):
    def install(responses) -> _StubRequests:
        stub = _StubRequests(responses)
        monkeypatch.setitem(sys.modules, "requests", stub)
        return stub

    return install


@pytest.fixture(autouse=True)
def _clear_throttle():
    from app.ai_features.runtime import reset_throttle_cache

    reset_throttle_cache()
    yield
    reset_throttle_cache()


def _serper_settings(**overrides: str):
    base = {
        "AI_FEATURES_ENABLED": "true",
        "AI_MARKET_RESEARCH_ENABLED": "true",
        "AI_MARKET_RESEARCH_PROVIDER": "serper_shopping",
        "AI_MARKET_RESEARCH_MIN_INTERVAL_SECONDS": "0",
        "SERPER_API_KEY": "test-key",
    }
    base.update(overrides)
    return build_settings(base)


def test_market_research_is_off_on_a_fresh_clone() -> None:
    assert ALL_OFF.market_research_enabled is False
    assert ALL_OFF.capability_enabled(Capability.MARKET_RESEARCH) is False
    status = capability_status(Capability.MARKET_RESEARCH, ALL_OFF)
    assert status.enabled is False
    assert status.available is False
    assert "AI_FEATURES_ENABLED" in status.reason
    assert status.as_dict()["enableVariable"] == "AI_MARKET_RESEARCH_ENABLED"


def test_an_endless_response_is_abandoned_rather_than_buffered(stub_requests) -> None:
    stub_requests(_StubResponse(200, {"Content-Type": "application/json"}, b"x" * (3 * 1024 * 1024)))
    with pytest.raises(ProviderFailed) as caught:
        research_market(BRIEF, settings=_serper_settings())
    assert "abandoned" in caught.value.message


def _catalogue_settings(path: Path, **overrides: str):
    base = {
        "AI_FEATURES_ENABLED": "true",
        "AI_MARKET_RESEARCH_ENABLED": "true",
        "AI_MARKET_RESEARCH_PROVIDER": "local_catalogue",
        "AI_MARKET_RESEARCH_CATALOGUE_PATH": str(path),
        "AI_MARKET_RESEARCH_MIN_INTERVAL_SECONDS": "0",
    }
    base.update(overrides)
    return build_settings(base)


def test_an_enormous_catalogue_is_refused_before_a_byte_is_read(tmp_path) -> None:
    from app.ai_features.providers import local_catalogue

    path = tmp_path / "prices.csv"
    path.write_text(
        "name,seller,price\n" + "x,y,1\n" * (local_catalogue._MAX_CATALOGUE_BYTES // 6),
        encoding="utf-8",
    )
    with pytest.raises(ProviderFailed) as caught:
        research_market(BRIEF, settings=_catalogue_settings(path))
    assert "catalogue limit" in caught.value.message
