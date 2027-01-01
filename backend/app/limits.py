"""A simple request limit, kept in memory. Each API process counts for itself.

The visitor is the address of the caller. Behind the website, uvicorn reads it from
X-Forwarded-For, and only when the website's own address is trusted (FORWARDED_ALLOW_IPS, by
default 127.0.0.1). The overall limit holds even if someone invents addresses.
"""

import math
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException, Request, status


class RateLimit:
    def __init__(self, per_visitor: int, overall: int, seconds: int = 60) -> None:
        self.per_visitor = per_visitor
        self.overall = overall
        self.seconds = seconds
        self._seen: deque[tuple[float, str]] = deque()  # never longer than overall
        self._lock = Lock()

    def wait(self, visitor: str, now: float) -> int:
        """Seconds to wait, or 0 if the request may go on. Refused requests are not counted."""
        with self._lock:
            while self._seen and self._seen[0][0] <= now - self.seconds:
                self._seen.popleft()
            own = [when for when, who in self._seen if who == visitor]
            if len(own) >= self.per_visitor:
                oldest = own[0]
            elif len(self._seen) >= self.overall:
                oldest = self._seen[0][0]
            else:
                self._seen.append((now, visitor))
                return 0
            return max(1, math.ceil(oldest + self.seconds - now))

    def clear(self) -> None:
        with self._lock:
            self._seen.clear()

    def __call__(self, request: Request) -> None:
        visitor = request.client.host if request.client else ""
        if seconds := self.wait(visitor, time.monotonic()):
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Too many tries. Please wait {seconds} seconds.",
                headers={"Retry-After": str(seconds)},
            )
