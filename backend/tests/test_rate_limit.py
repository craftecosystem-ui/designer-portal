import httpx
import pytest

from app.scale import rate_limit
from app.scale.rate_limit import (
    _CREDENTIAL_REFUSAL,
    _GENERIC_REFUSAL,
    RateLimitMiddleware,
)

_UNLIMITED = 10_000

@pytest.fixture(autouse=True)
def _no_shared_window(monkeypatch: pytest.MonkeyPatch) -> None:
    async def never_shared(_key: str, _window: float) -> int | None:
        return None

    monkeypatch.setattr(rate_limit, "shared_window_hit", never_shared)


def _stub(status_code: int = 200) -> object:
    async def app(scope: object, receive: object, send: object) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": b"{}"})

    return app


def _client(
    inner: object,
    *,
    requests: int = _UNLIMITED,
    window_seconds: float = 60.0,
    credential_failures: int = 3,
    credential_window_seconds: float = 300.0,
    address: str = "203.0.113.7",
) -> httpx.AsyncClient:
    limited = RateLimitMiddleware(
        inner,
        requests=requests,
        window_seconds=window_seconds,
        credential_failures=credential_failures,
        credential_window_seconds=credential_window_seconds,
    )
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=limited, client=(address, 44321)),
        base_url="http://rl.test",
    )


async def test_a_burst_up_to_the_limit_is_allowed_and_the_next_request_is_refused() -> None:
    async with _client(_stub(), requests=3, window_seconds=60.0) as client:
        first = [(await client.get("/api/anything")).status_code for _ in range(3)]
        refused = await client.get("/api/anything")

    assert first == [200, 200, 200]
    assert refused.status_code == 429
    assert refused.json()["detail"] == _GENERIC_REFUSAL


async def test_the_health_probes_are_never_limited() -> None:
    async with _client(_stub(), requests=1, window_seconds=60.0) as client:
        verdicts = [(await client.get("/health")).status_code for _ in range(5)]
        ready = [(await client.get("/health/ready")).status_code for _ in range(5)]

    assert verdicts == [200] * 5
    assert ready == [200] * 5


@pytest.mark.parametrize("path", ["/api/auth/login", "/api/datasets/token"])
async def test_wrong_passwords_close_the_door_after_the_budget_is_spent(path: str) -> None:
    async with _client(_stub(401), credential_failures=3) as client:
        guesses = [(await client.post(path)).status_code for _ in range(3)]
        refused = await client.post(path)

    assert guesses == [401, 401, 401]
    assert refused.status_code == 429
    assert refused.json()["detail"] == _CREDENTIAL_REFUSAL
    assert refused.headers["x-ratelimit-limit"] == "3"


async def test_the_two_doors_share_one_budget() -> None:
    async with _client(_stub(401), credential_failures=2) as client:
        assert (await client.post("/api/auth/login")).status_code == 401
        assert (await client.post("/api/auth/login")).status_code == 401
        assert (await client.post("/api/datasets/token")).status_code == 429


async def test_a_successful_sign_in_never_spends_the_budget() -> None:
    async with _client(_stub(200), credential_failures=3) as client:
        verdicts = [(await client.post("/api/auth/login")).status_code for _ in range(50)]

    assert verdicts == [200] * 50


async def test_rotating_the_bearer_token_does_not_buy_a_fresh_sign_in_allowance() -> None:
    async with _client(_stub(401), credential_failures=3) as client:
        guesses = [
            (
                await client.post("/api/auth/login", headers={"Authorization": f"Bearer junk-{n}"})
            ).status_code
            for n in range(3)
        ]
        refused = await client.post(
            "/api/auth/login", headers={"Authorization": "Bearer junk-fresh"}
        )

    assert guesses == [401, 401, 401]
    assert refused.status_code == 429


async def test_the_general_allowance_still_applies_to_the_sign_in_path() -> None:
    async with _client(
        _stub(422), requests=2, window_seconds=60.0, credential_failures=50
    ) as client:
        allowed = [(await client.post("/api/auth/login")).status_code for _ in range(2)]
        refused = await client.post("/api/auth/login")

    assert allowed == [422, 422]
    assert refused.status_code == 429
    assert refused.json()["detail"] == _GENERIC_REFUSAL
