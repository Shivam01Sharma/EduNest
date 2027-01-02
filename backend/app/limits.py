"""A simple request limit, kept in memory. Each API process counts for itself.

The visitor is the address of the caller. Behind the website, uvicorn reads it from
X-Forwarded-For, and only when the website's own address is trusted (FORWARDED_ALLOW_IPS, by
default 127.0.0.1). The overall limit holds even if someone invents addresses.
"""

import math
import time
from collections import OrderedDict, deque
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


class FailedTries:
    """Counts wrong logins for each key, such as a login name or an address. A try is counted
    before the password is checked, so many tries at once cannot slip through, and taken back when
    it was right. When there are too many keys, the oldest is forgotten instead of refusing all."""

    def __init__(self, most: int, seconds: int = 15 * 60, keys: int = 10_000) -> None:
        self.most, self.seconds, self.keys = most, seconds, keys
        self._seen: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = Lock()

    def start(self, key: str, now: float) -> int:
        """Counts the try and gives 0, or gives the seconds to wait."""
        with self._lock:
            tries = self._seen.setdefault(key, deque(maxlen=self.most))
            self._seen.move_to_end(key)
            while tries and tries[0] <= now - self.seconds:
                tries.popleft()
            if len(tries) >= self.most:
                return max(1, math.ceil(tries[0] + self.seconds - now))
            tries.append(now)
            while len(self._seen) > self.keys:
                self._seen.popitem(last=False)
            return 0

    def right(self, key: str, *, forget: bool) -> None:
        """The password was right: take back this try, or all tries of this key."""
        with self._lock:
            tries = self._seen.get(key)
            if tries and not forget:
                tries.pop()
            if not tries or forget:
                self._seen.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._seen.clear()


class LoginLimit:
    """Wrong passwords in 15 minutes: 8 for one name from one address, 40 for one name from
    everywhere, 60 from one address. A school shares one address, and right logins do not count."""

    def __init__(self) -> None:
        self.limits = (FailedTries(8), FailedTries(40), FailedTries(60))

    @staticmethod
    def _keys(name: str, address: str) -> tuple[str, str, str]:
        return f"{address} {name}", name, address

    def start(self, name: str, address: str) -> None:
        now, begun = time.monotonic(), []
        for limit, key in zip(self.limits, self._keys(name, address), strict=True):
            if seconds := limit.start(key, now):
                for other, own in begun:
                    other.right(own, forget=False)
                raise HTTPException(
                    status.HTTP_429_TOO_MANY_REQUESTS,
                    f"Too many wrong tries. Please wait {math.ceil(seconds / 60)} minutes.",
                    headers={"Retry-After": str(seconds)},
                )
            begun.append((limit, key))

    def right(self, name: str, address: str) -> None:
        for at, key in enumerate(self._keys(name, address)):
            self.limits[at].right(key, forget=at == 0)

    def clear(self) -> None:
        for limit in self.limits:
            limit.clear()
