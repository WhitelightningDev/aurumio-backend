from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import uuid
from typing import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.db.session import get_session
from app.models.idempotency import IdempotencyKey


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Adds X-Request-ID header for traceability."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:  # type: ignore[override]
        rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Trace-ID"] = rid
        return response


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Stores and replays responses for requests with Idempotency-Key within TTL.

    Applies only to mutating methods (POST/PUT/PATCH/DELETE). Response body is stored
    when JSON and status < 500.
    """

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:  # type: ignore[override]
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await call_next(request)

        key = request.headers.get("Idempotency-Key")
        if not key:
            return await call_next(request)

        settings = get_settings()
        body_bytes = await request.body()
        # restore request stream for downstream handlers
        request._body = body_bytes  # type: ignore[attr-defined]

        user_id = getattr(getattr(request, "user", None), "id", None) or request.headers.get("X-User-Id", "")
        hash_src = f"{request.method}|{request.url.path}|{body_bytes!r}|{user_id}"
        req_hash = hashlib.sha256(hash_src.encode()).hexdigest()

        async with get_session() as session:
            # Check existing within TTL
            now = dt.datetime.utcnow()
            from sqlalchemy import select
            res = await session.execute(
                select(IdempotencyKey).where(
                    IdempotencyKey.key == key,
                    IdempotencyKey.request_hash == req_hash,
                    IdempotencyKey.expires_at != None,  # noqa: E711
                    IdempotencyKey.expires_at > now,
                )
            )
            row = res.scalars().first()
            if row and row.response_status_code:
                content = row.response_payload or "{}"
                headers = {"X-Idempotent-Replayed": "true"}
                return Response(content=content, media_type="application/json", status_code=row.response_status_code, headers=headers)

        # Not found, process request and capture response
        response = await call_next(request)

        # Store only JSON and <500
        if response.headers.get("content-type", "").startswith("application/json") and response.status_code < 500:
            body = b"".join([chunk async for chunk in response.body_iterator])  # type: ignore[attr-defined]
            # Reconstruct response iterator
            async def new_iter():
                yield body

            response.body_iterator = new_iter()
            payload = body.decode()
            async with get_session() as session:
                expire_at = dt.datetime.utcnow() + dt.timedelta(seconds=settings.IDEMPOTENCY_TTL_SECONDS)
                await session.merge(
                    IdempotencyKey(
                        key=key,
                        user_id=str(user_id) if user_id else None,
                        request_hash=req_hash,
                        response_status_code=response.status_code,
                        response_payload=payload,
                        expires_at=expire_at,
                    )
                )
                await session.commit()

        return response
