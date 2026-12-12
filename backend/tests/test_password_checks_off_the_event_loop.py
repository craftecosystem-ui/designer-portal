from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.routes import auth as auth_routes, datasets as dataset_routes
from app.core import security
from app.scale import rate_limit
from app.services import identity


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(auth_routes.router, prefix="/api")
    app.include_router(dataset_routes.router, prefix="/api")
    return app


def _client(app: FastAPI, address: str = "203.0.113.7") -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, client=(address, 44321)), base_url="http://pw.test"
    )


@pytest.fixture(autouse=True)
def _nobody_is_found(monkeypatch: pytest.MonkeyPatch) -> None:
    async def not_found(_raw: Any) -> identity.IdentityLookup:
        return identity.IdentityLookup(identity.NOT_FOUND)

    async def no_user(**_kwargs: Any) -> None:
        return None

    monkeypatch.setattr(auth_routes.identity, "resolve_identifier", not_found)
    monkeypatch.setattr(dataset_routes, "db", SimpleNamespace(user=SimpleNamespace(find_unique=no_user)))
    rate_limit.reset_account_credential_budget()
    yield
    rate_limit.reset_account_credential_budget()


def _fast_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(security.bcrypt, "checkpw", lambda _password, _hashed: False)


@pytest.mark.parametrize("path", ["/api/auth/login", "/api/datasets/token"])
async def test_rotating_the_identifier_does_not_buy_unlimited_password_checks(
    monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    _fast_checks(monkeypatch)
    async with _client(_app()) as client:
        verdicts = [
            (
                await client.post(path, json={"email": f"u{n}@example.test", "password": "dummy-pass"})
            ).status_code
            for n in range(80)
        ]

    assert 429 in verdicts, verdicts
