from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.services.dictation_cap import CapUnavailable


async def cap_unavailable_handler(_request: Request, exc: Exception) -> JSONResponse:
    seconds = getattr(exc, "retry_after_seconds", None) or 60
    detail = getattr(exc, "detail", None) or str(exc)
    return JSONResponse(
        status_code=429,
        content={"detail": detail, "retryAfterSeconds": seconds},
        headers={"Retry-After": str(seconds), "Cache-Control": "no-store"},
    )


def install_cap_unavailable_handler(app: FastAPI) -> None:
    app.add_exception_handler(CapUnavailable, cap_unavailable_handler)
