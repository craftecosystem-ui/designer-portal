from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

from app.api.routes import artisan_duplicates as routes, cross_portal as cp

SETTINGS = SimpleNamespace(
    cross_portal_identity_enabled=True,
    cross_portal_token="t" * 40,
    aadhaar_fingerprint_key="k" * 40,
    field_repository_api_url="https://api.docs.example/api",
)
FINGERPRINT = "ab" * 32


def test_the_remote_view_looks_the_peer_up_by_the_stored_fingerprint(monkeypatch):
    artisan = SimpleNamespace(id="a-1", aadhaarFingerprint=FINGERPRINT, pehchanCardNumber="PC-1")
    sent: list[tuple[Any, Any]] = []
    logged: list[str] = []

    async def find_unique(*, where):
        return artisan if where == {"id": "a-1"} else None

    async def lookup(settings, code, pehchan, user):
        sent.append((code, pehchan))
        return {"artisanId": "r-1", "matchedBy": "AADHAAR"}

    async def log(user, action, outcome, **kwargs):
        logged.append(outcome)

    async def prefill(match):
        return {
            "remoteArtisanId": match["artisanId"],
            "matchedBy": match["matchedBy"],
            "fields": {},
            "craft": None,
            "statedAddress": None,
        }

    monkeypatch.setattr(routes, "get_settings", lambda: SETTINGS)
    monkeypatch.setattr(routes, "db", SimpleNamespace(artisan=SimpleNamespace(find_unique=find_unique)))
    monkeypatch.setattr(cp, "_lookup", lookup)
    monkeypatch.setattr(cp, "_log", log)
    monkeypatch.setattr(cp, "_prefill", prefill)

    pair = SimpleNamespace(artisanAId="a-1", remoteArtisanId="r-1")
    view = asyncio.run(routes._remote_view(pair, SimpleNamespace(id="u-1")))

    assert sent == [(FINGERPRINT, "PC-1")]
    assert logged == ["MATCH"]
    assert view["artisanId"] == "r-1"
    assert view["matchedBy"] == "AADHAAR"
