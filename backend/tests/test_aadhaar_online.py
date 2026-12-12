from __future__ import annotations

import asyncio
import base64
import hashlib

import pytest
from aadhaar_support import TEST_NAME, FakeAsa, make_identity
from lxml import etree
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.services.aadhaar import xmldsig
from app.services.aadhaar.identity import AadhaarError
from app.services.aadhaar.online import config as online_config, messages, service, throttle

TEST_UID = "234123412346"
TEST_VID = "9999123412341234"


def _verhoeff_complete(stem: str) -> str:
    from app.services.artisan_identity import verhoeff_ok

    for digit in "0123456789":
        if verhoeff_ok(stem + digit):
            return stem + digit
    raise AssertionError("no check digit")


TEST_UID = _verhoeff_complete("23412341234")
TEST_VID = _verhoeff_complete("999912341234123")


@pytest.fixture(scope="module")
def keys():
    return {
        "aua": make_identity("TEST AUA signer"),
        "enc": make_identity("TEST UIDAI encryption"),
        "sig": make_identity("TEST UIDAI response signer"),
    }


def _config(keys, **overrides) -> online_config.OnlineConfig:
    values = {
        "env": "preprod",
        "aua_code": "TESTAUA",
        "sub_aua_code": "TESTAUA",
        "aua_license_key": "aua-lk",
        "asa_license_key": "asa/lk+=",
        "kua_license_key": None,
        "otp_url": "https://asa.test/otp/2.5",
        "auth_url": "https://asa.test/auth/2.5",
        "kyc_url": "https://asa.test/kyc/2.5",
        "signing_key": keys["aua"].key,
        "signing_certificate": keys["aua"].certificate,
        "encryption_certificate": keys["enc"].certificate,
        "response_certificates": (keys["sig"].certificate,),
        "timeout_seconds": 5.0,
        "ekyc": False,
        "name_check": True,
        "otp_channel": "00",
        "throttle_salt": b"test-salt",
        "limit_per_user": 5,
        "limit_per_uid": 3,
        "window_minutes": 60,
    }
    values.update(overrides)
    return online_config.OnlineConfig(**values)


@pytest.fixture
def asa(keys, monkeypatch):
    fake = FakeAsa(aua=keys["aua"], uidai_encryption=keys["enc"], uidai_signing=keys["sig"])
    monkeypatch.setattr(service, "transport", fake.transport())
    monkeypatch.setattr(service, "load_online_config", lambda: _config(keys))

    async def admit(*_args, **_kwargs):
        return None

    monkeypatch.setattr(throttle, "admit", admit)
    return fake


def _run(coro):
    return asyncio.run(coro)


def _otp(uid=TEST_UID):
    return _run(service.send_otp(uid, actor_id="u1", subject="user:u1"))


def _verify(issued, uid=TEST_UID, otp="123456", **kwargs):
    return _run(
        service.verify_otp(
            uid, otp, issued.txn, issued.token, actor_id=kwargs.get("actor", "u1"),
            subject=kwargs.get("subject", "user:u1"), recorded_name=TEST_NAME,
        )
    )


def test_auth_request_is_signed_and_its_pid_decrypts_with_the_uidai_key(keys):
    fake = FakeAsa(aua=keys["aua"], uidai_encryption=keys["enc"], uidai_signing=keys["sig"])
    ts = "2026-10-16T16:52:11"
    signed = messages.auth_request(
        TEST_UID, "DPWtxn", "654321", ts, _config(keys), name="Kamla Devi"
    )
    root = xmldsig.parse(signed)
    xmldsig.verify_enveloped(root, [keys["aua"].certificate])
    assert root.tag == "Auth" and root.get("ver") == "2.5" and root.get("rc") == "Y"
    assert root.get("tid") == "" and root.find("Uses").get("otp") == "y"
    assert root.find("Uses").get("pi") == "y"
    assert root.find("Skey").get("ci") == keys["enc"].certificate.not_valid_after_utc.strftime("%Y%m%d")
    data = base64.b64decode(root.find("Data").text)
    assert data[:19] == ts.encode()
    pid, mac = fake.decrypt_pid(root)
    assert mac == hashlib.sha256(pid).digest()
    pid_root = etree.fromstring(pid)
    assert pid_root.get("ts") == ts and pid_root.get("ver") == "2.0"
    assert pid_root.find("Pv").get("otp") == "654321"
    assert pid_root.find("Demo/Pi").get("name") == "Kamla Devi"
    assert pid_root.find("Demo/Pi").get("mv") == "100"
    assert b"654321" not in signed and b"Kamla" not in signed


def test_correct_otp_authenticates(asa):
    identity = _verify(_otp())
    assert identity.method == "ONLINE_OTP"
    assert identity.last4 == TEST_UID[-4:]
    assert identity.uidai_name_match is True
    assert identity.name is None and identity.txn


def test_wrong_otp_is_refused_in_plain_words(asa):
    with pytest.raises(AadhaarError) as refused:
        _verify(_otp(), otp="000000")
    assert refused.value.code == "uidai_400"
    assert "code is not correct" in refused.value.message


def test_token_binds_the_txn_to_the_caller_and_the_number(asa):
    issued = _otp()
    for kwargs in ({"actor": "someone-else"}, {"subject": "artisan:other"}):
        with pytest.raises(AadhaarError) as refused:
            _verify(issued, **kwargs)
        assert refused.value.code == "otp_session"
    with pytest.raises(AadhaarError) as refused:
        _verify(issued, uid=TEST_VID)
    assert refused.value.code == "otp_session"


def test_answer_signed_by_anyone_but_uidai_is_refused(asa, keys, monkeypatch):
    issued = _otp()
    stranger = make_identity("not UIDAI")
    monkeypatch.setattr(asa, "uidai_signing", stranger)
    with pytest.raises(AadhaarError) as refused:
        _verify(issued)
    assert refused.value.code == "response_unverified"


def test_invalid_numbers_never_leave_the_server(asa):
    for bad in ("123412341234", "23412341234", "abcd", "2341234123456"):
        with pytest.raises(AadhaarError) as refused:
            _otp(bad)
        assert refused.value.code == "invalid_uid"
    assert asa.seen == []


def _settings(**overrides) -> Settings:
    base = get_settings().model_dump(by_alias=True)
    base.update(overrides)
    return Settings(**base)


def test_online_auth_refuses_to_enable_with_any_credential_missing():
    with pytest.raises(ValidationError) as refused:
        _settings(AADHAAR_ONLINE_AUTH_ENABLED=True)
    text = str(refused.value)
    for name in ("AADHAAR_AUA_CODE", "AADHAAR_ASA_LICENSE_KEY", "AADHAAR_AUA_SIGNING_PFX_PATH",
                 "AADHAAR_THROTTLE_SALT"):
        assert name in text
