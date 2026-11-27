"""In-process sliding-window rate limiter (per identity).

Bounded memory. State is per-process: with N replicas the effective limit is
N x the configured value; use a shared store (Redis / API gateway) at scale.
"""
from __future__ import annotations

import threading
import time
from collections import OrderedDict, deque


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_s: float = 60.0, max_keys: int = 10_000,
                 clock=time.monotonic) -> None:
        self.limit, self.window, self.max_keys, self._clock = limit, window_s, max_keys, clock
        self._hits: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """Record a hit. Returns (allowed, retry_after_seconds)."""
        if self.limit <= 0:
            return True, 0
        now = self._clock()
        with self._lock:
            q = self._hits.pop(key, None) or deque()
            while q and now - q[0] >= self.window:
                q.popleft()
            allowed = len(q) < self.limit
            if allowed:
                q.append(now)
            retry = 0 if allowed else max(1, int(self.window - (now - q[0])) + 1)
            self._hits[key] = q          # re-insert -> most recently used
            while len(self._hits) > self.max_keys:
                self._hits.popitem(last=False)
            return allowed, retry
