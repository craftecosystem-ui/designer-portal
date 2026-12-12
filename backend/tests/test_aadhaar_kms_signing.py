from __future__ import annotations

from typing import Any

import pytest
from aadhaar_support import make_identity
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, utils
from lxml import etree

from app.services.aadhaar import xmldsig
from app.services.aadhaar.online.kms_signer import KmsRsaSigner, KmsSigningError, check

KEY_ID = "arn:aws:kms:ap-south-1:000000000000:key/test-aua-signing"


class FakeKms:
    def __init__(self, identity: Any, *, spec: str = "RSA_2048", usage: str = "SIGN_VERIFY",
                 state: str = "Enabled") -> None:
        self.identity = identity
        self.meta = {"KeySpec": spec, "KeyUsage": usage, "KeyState": state}
        self.sign_calls: list[dict[str, Any]] = []
        self.public_key_calls = 0

    def describe_key(self, KeyId: str) -> dict[str, Any]:
        assert KeyId == KEY_ID
        return {"KeyMetadata": {"KeyId": KeyId, **self.meta}}

    def get_public_key(self, KeyId: str) -> dict[str, Any]:
        assert KeyId == KEY_ID
        self.public_key_calls += 1
        der = self.identity.key.public_key().public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return {"PublicKey": der, "KeySpec": self.meta["KeySpec"]}

    def sign(self, KeyId: str, Message: bytes, MessageType: str, SigningAlgorithm: str) -> dict:
        assert KeyId == KEY_ID
        self.sign_calls.append({"len": len(Message), "type": MessageType, "alg": SigningAlgorithm})
        assert MessageType == "DIGEST" and SigningAlgorithm == "RSASSA_PKCS1_V1_5_SHA_256"
        signature = self.identity.key.sign(
            Message, padding.PKCS1v15(), utils.Prehashed(hashes.SHA256())
        )
        return {"KeyId": KeyId, "Signature": signature, "SigningAlgorithm": SigningAlgorithm}


@pytest.fixture(scope="module")
def aua():
    return make_identity("Test AUA (KMS)")


def test_an_enveloped_signature_made_in_kms_verifies_under_the_aua_certificate(aua) -> None:
    kms = FakeKms(aua)
    signer = KmsRsaSigner(KEY_ID, kms)
    root = etree.fromstring(b'<Otp uid="999999990019" ver="2.5" txn="T1"><Opts ch="00"/></Otp>')
    xmldsig.sign_enveloped(root, signer, aua.certificate)
    verified = xmldsig.verify_enveloped(etree.fromstring(etree.tostring(root)), [aua.certificate])
    assert verified.certificate == aua.certificate
    assert kms.sign_calls == [{"len": 32, "type": "DIGEST", "alg": "RSASSA_PKCS1_V1_5_SHA_256"}]


@pytest.mark.parametrize(
    "overrides",
    [{"spec": "RSA_4096"}, {"spec": "ECC_NIST_P256"}, {"usage": "ENCRYPT_DECRYPT"}, {"state": "Disabled"}],
)
def test_the_boot_check_refuses_the_wrong_kind_of_key(aua, overrides) -> None:
    with pytest.raises(KmsSigningError):
        check(KmsRsaSigner(KEY_ID, FakeKms(aua, **overrides)), aua.certificate)


def test_the_boot_check_refuses_a_certificate_for_another_key(aua) -> None:
    other = make_identity("Someone else")
    with pytest.raises(KmsSigningError, match="not the certificate"):
        check(KmsRsaSigner(KEY_ID, FakeKms(aua)), other.certificate)
