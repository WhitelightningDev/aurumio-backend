from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


_WINDOW_SECONDS = 60
_MAX_REQUESTS = 120  # light rate limit
_buckets: Dict[str, Deque[float]] = defaultdict(deque)


async def rate_limit_public(request: Request) -> None:
    """Very light in-memory rate limiter for public endpoints.

    Keys by client host + path. Allows `_MAX_REQUESTS` per `_WINDOW_SECONDS`.
    """
    now = time.time()
    key = f"{request.client.host}:{request.url.path}"
    q = _buckets[key]
    # drop old entries
    while q and now - q[0] > _WINDOW_SECONDS:
        q.popleft()
    if len(q) >= _MAX_REQUESTS:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
    q.append(now)

