"""Lightweight sliding-window rate limiter for sensitive auth endpoints.

Note: In-memory storage protects a single process/instance against brute-force bursts.
Multi-instance distributed rate limiting with Redis is planned in Phase 10.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import AppError

_lock = threading.Lock()
_buckets: dict[str, deque[float]] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


def check_rate_limit(
    request: Request,
    *,
    bucket: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """Enforce max_requests within window_seconds per (bucket, client_ip)."""
    now = time.monotonic()
    cutoff = now - window_seconds
    key = f"{bucket}:{_client_ip(request)}"

    with _lock:
        entries = _buckets[key]
        while entries and entries[0] <= cutoff:
            entries.popleft()
        if len(entries) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - entries[0])))
            raise AppError(
                status_code=429,
                code="RATE_LIMITED",
                message=(
                    f"Too many attempts right now. Please wait about {retry_after} seconds "
                    "and try again."
                ),
                details=[{"field": "retry_after", "message": str(retry_after)}],
            )
        entries.append(now)


def reset_rate_limits() -> None:
    """Clear rate-limit buckets (used by automated tests)."""
    with _lock:
        _buckets.clear()
