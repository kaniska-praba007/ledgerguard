import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import logsafe
from app.agents.budget import AgentSettings
from app.agents.registry import load_registry
from app.api.ask_routes import router as ask_router
from app.api.audit_routes import router as audit_router
from app.api.channel_routes import router as channel_router
from app.api.gstin_routes import router as gstin_router
from app.api.health_routes import router as health_router
from app.api.routes import router
from app.api.story_routes import router as story_router
from app.api.voice_routes import router as voice_router
from app.channels.telegram import link_ttl
from app.ratelimit import (
    ASKS,
    DEMO_RESETS,
    LINK_CODES,
    PROCESSING,
    SPEECH,
    SUPPLIER_REPLIES,
    UPLOADS,
    per_hour,
)
from app.rules.packs import load_packs

DEFAULT_ORIGIN = "http://localhost:3000"


def allowed_origins() -> list[str]:
    """CORS_ALLOWED_ORIGINS, comma-separated. A trailing slash would never match an Origin."""
    raw = os.environ.get("CORS_ALLOWED_ORIGINS", "")
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return origins or [DEFAULT_ORIGIN]


def allowed_origin_regex() -> str | None:
    """Optional CORS_ALLOWED_ORIGIN_REGEX for dynamic preview origins (e.g. Vercel previews)."""
    raw = os.environ.get("CORS_ALLOWED_ORIGIN_REGEX", "").strip()
    return raw or None


def add_cors(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_origin_regex=allowed_origin_regex(),
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
        expose_headers=[
            "Content-Disposition",
            "X-Document-SHA256",
            "Retry-After",
            "X-Speech-Provider",
        ],
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.packs = load_packs()  # raises PackError: a bad pack stops startup (K1)
    (
        per_hour(UPLOADS),
        per_hour(PROCESSING),
        per_hour(SUPPLIER_REPLIES),
        per_hour(DEMO_RESETS),
        per_hour(ASKS),
        per_hour(SPEECH),
        per_hour(LINK_CODES),
        link_ttl(),
    )  # a non-numeric limit stops startup too
    load_registry()  # a bad agent or prompt file stops startup
    AgentSettings.from_env()  # so does a cost cap or price that is not a number
    yield


logsafe.install()
app = FastAPI(title="LedgerGuard AI", version="0.1.0", lifespan=lifespan)
add_cors(app)
app.include_router(router)
app.include_router(story_router)
app.include_router(gstin_router)
app.include_router(channel_router)
app.include_router(ask_router)
app.include_router(voice_router)
app.include_router(audit_router)
app.include_router(health_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
