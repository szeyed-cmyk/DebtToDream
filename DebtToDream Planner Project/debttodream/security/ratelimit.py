# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Small in-memory sliding-window rate limiter (per process)."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit, self.window = limit, window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, key: str, now: float) -> deque:
        hits = self._hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        return hits

    def blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._trim(key, time.monotonic())) >= self.limit

    def hit(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            self._trim(key, now).append(now)
            if len(self._hits) > 20000:
                for k in [k for k, v in self._hits.items() if not v][:10000]:
                    self._hits.pop(k, None)

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)


login_ip = RateLimiter(20, 15 * 60)       # failed logins per IP
login_user = RateLimiter(5, 15 * 60)      # failed logins per username
signup_ip = RateLimiter(5, 60 * 60)       # new accounts per IP
demo_ip = RateLimiter(20, 10 * 60)        # demo sandboxes per IP


forgot_ip = RateLimiter(10, 15 * 60)      # recovery-code reset attempts per IP
forgot_user = RateLimiter(5, 15 * 60)     # recovery-code reset attempts per username
recovery_pw = RateLimiter(5, 15 * 60)     # wrong current-password attempts when regenerating a code
import_ip = RateLimiter(10, 15 * 60)       # backup imports per IP
