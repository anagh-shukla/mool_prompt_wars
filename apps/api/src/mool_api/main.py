"""FastAPI application entrypoint for MOOL (मूल)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from mool_api.api.middleware import SecurityHeadersMiddleware, limiter
from mool_api.api.routes import router
from mool_api.infra.config import get_settings

settings = get_settings()

app = FastAPI(
    title="MOOL (मूल) API",
    version="0.1.0",
    description="Grievance root-cause analytics API for CM Helpline 181.",
    openapi_url="/v1/openapi.json",
    docs_url="/v1/docs",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)
app.include_router(router)
