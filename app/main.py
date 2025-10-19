from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

import orjson
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import Settings, get_settings
from app.core.errors import AppError, app_error_handler
from app.core.middleware import IdempotencyMiddleware, RequestIdMiddleware
from app.db.session import init_engine
from app.routers import admin, auth, files, market, offers, transactions, user


def _json_dumps(v, *, default):
    return orjson.dumps(v, default=default).decode()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = get_settings()
    # Ensure upload directory exists
    Path(settings.FILE_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

    # Initialize DB engine on startup
    await init_engine(settings.DATABASE_URL)
    yield
    # Nothing special on shutdown; engine disposed by atexit


def create_app() -> FastAPI:
    settings: Settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.ALLOWED_ORIGINS.split(",")],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request ID and Idempotency middlewares
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(IdempotencyMiddleware)

    # Error handling
    app.add_exception_handler(AppError, app_error_handler)

    # Routers
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(user.router, prefix="/api/v1/users", tags=["users"])
    app.include_router(market.router, prefix="/api/v1/market", tags=["market"])
    app.include_router(offers.router, prefix="/api/v1/offers", tags=["offers"])
    app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["transactions"])
    app.include_router(files.router, prefix="/api/v1/files", tags=["files"])
    app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])

    return app


app = create_app()
