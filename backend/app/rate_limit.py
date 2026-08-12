"""Limitador de peticiones simple en memoria (por IP).

Sin dependencias externas; funciona detrás del proxy de Render
leyendo X-Forwarded-For. Adecuado para un solo worker de uvicorn.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.config import settings


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)

    def client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def check(self, request: Request) -> None:
        if self.max_requests <= 0:
            return
        now = time.monotonic()
        ip = self.client_ip(request)
        window = self._hits[ip]
        while window and now - window[0] > self.window_seconds:
            window.popleft()
        if len(window) >= self.max_requests:
            raise HTTPException(status_code=429, detail="Demasiadas peticiones")
        window.append(now)

    def reset(self) -> None:
        self._hits.clear()


def rate_limit_check(request: Request) -> None:
    limiter.check(request)


limiter = RateLimiter(settings.rate_limit_per_minute)
