"""In-memory sliding-window rate limiter for analysis endpoints."""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.config import get_settings

_hits: dict[str, deque[float]] = defaultdict(deque)


def enforce_analysis_rate_limit(request: Request) -> None:
    limit = get_settings().rate_limit_per_minute
    key = f"{(request.client.host if request.client else 'unknown')}:analyze"
    now = time.monotonic()
    bucket = _hits[key]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit reached ({limit} analyses per minute). Please wait a moment.",
        )
    bucket.append(now)
