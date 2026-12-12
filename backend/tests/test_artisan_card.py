from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services import artisan_card as ac

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "shared" / "artisan-card-vectors.json").read_text(encoding="utf-8"))
KEY = VECTORS["tags"]["key"]
PREVIOUS = "test-only-previous-artisan-card-key-not-a-secret-01"


@pytest.mark.parametrize("case", VECTORS["shortCodes"], ids=lambda c: c["shortCode"])
def test_the_check_and_short_code_vectors(case):
    assert ac.check(case["issuer"], case["code"]) == case["check"]
    assert ac.short_code(case["issuer"], case["code"]) == case["shortCode"]


@pytest.mark.parametrize("case", VECTORS["parse"], ids=lambda c: c["input"] or "<empty>")
def test_the_parse_vectors(case):
    if "expect" in case:
        assert ac.parse(case["input"]).as_dict() == case["expect"]
    else:
        with pytest.raises(ac.CardParseError) as caught:
            ac.parse(case["input"])
        assert caught.value.reason == case["error"]


@pytest.mark.parametrize(
    "case", VECTORS["tags"]["cases"], ids=lambda c: f"{c['issuer']}{c['keyVersion']}-{c['code']}"
)
def test_the_tag_vectors_under_the_test_key(case):
    assert ac.tag(KEY, case["issuer"], case["keyVersion"], case["code"]) == case["tag"]
    assert ac.payload(KEY, case["issuer"], case["keyVersion"], case["code"]) == case["payload"]
    assert len(case["payload"]) == 35
    parsed = ac.parse(case["payload"])
    assert (parsed.issuer, parsed.code, parsed.keyVersion, parsed.tag, parsed.typed) == (
        case["issuer"], case["code"], case["keyVersion"], case["tag"], False,
    )


def _settings(version: int, previous: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        artisan_cards_enabled=True,
        artisan_card_key=KEY,
        artisan_card_key_version=version,
        artisan_card_key_previous=previous,
        artisan_card_issuer="D",
    )


def test_a_tag_verifies_only_under_its_own_key_and_version():
    current = ac.parse(ac.payload(KEY, "D", 2, "7K3QM9XA2F"))
    old = ac.parse(ac.payload(PREVIOUS, "D", 1, "7K3QM9XA2F"))
    assert ac.verify(_settings(2), current)
    assert not ac.verify(_settings(2), old)
    assert ac.verify(_settings(2, PREVIOUS), old)
    assert not ac.verify(_settings(2), ac.parse(ac.payload(KEY, "D", 3, "7K3QM9XA2F")))
    assert not ac.verify(_settings(3, PREVIOUS), ac.parse(ac.payload(PREVIOUS, "D", 1, "7K3QM9XA2F")))
    forged = ac.parse(f"CXA1:D2:7K3QM9XA2G:{current.tag}")
    assert not ac.verify(_settings(2), forged)
    assert ac.verify(_settings(2), ac.parse(ac.short_code("D", "7K3QM9XA2F")))


def test_the_payload_carries_no_personal_data_and_no_record_id():
    artisan_id = "clx0abc123def456ghi789jk"
    fingerprint = "a" * 64
    for _ in range(200):
        code = ac.new_code()
        token = ac.payload(KEY, "D", 1, code)
        assert re.fullmatch(r"CXA1:D1:[0-9A-Z]{10}:[0-9A-Z]{16}", token)
        assert artisan_id.upper() not in token and artisan_id not in token
        assert fingerprint not in token.lower()
        assert not re.search(r"\d{12}", token), "no 12-digit run (an Aadhaar) can appear"
        short = ac.short_code("D", code)
        assert not re.search(r"\d{12}", short.replace("-", ""))


def test_a_new_code_is_never_all_digits_so_the_short_code_cannot_read_as_an_aadhaar(monkeypatch):
    draws = iter("0123456789" * 3 + "A123456789")
    monkeypatch.setattr(ac.secrets, "choice", lambda _alphabet: next(draws))
    code = ac.new_code()
    assert code == "A123456789"
    for issuer in ac.ISSUERS:
        assert not re.search(r"\d{12}", ac.short_code(issuer, code).replace("-", ""))


def test_the_shared_module_is_the_same_bytes_in_both_portals():
    for candidate in (ROOT.parent / ROOT.name.replace("dp-", "doc-", 1), Path("C:/dev/IIT/documentation-portal")):
        other = candidate / "backend/app/services/artisan_card.py"
        if other.is_file():
            mine = (ROOT / "backend/app/services/artisan_card.py").read_text(encoding="utf-8")
            assert mine.replace("\r\n", "\n") == other.read_text(encoding="utf-8").replace("\r\n", "\n")
            vectors = candidate / "shared/artisan-card-vectors.json"
            if vectors.is_file():
                assert vectors.read_text(encoding="utf-8").replace("\r\n", "\n") == (
                    ROOT / "shared/artisan-card-vectors.json"
                ).read_text(encoding="utf-8").replace("\r\n", "\n")
            return
    pytest.skip("no sibling checkout")
