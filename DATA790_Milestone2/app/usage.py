"""Global daily cap on real-model queries (protects the API key / budget on a public demo).

Counts UTC calendar days, in-process (resets on restart or redeploy; with N replicas the
effective cap is N x the setting). Cache hits are free and are not counted.
"""
from __future__ import annotations

import threading
import time


class DailyCap:
    def __init__(self, limit: int, clock=time.time) -> None:
        self.limit, self._clock = limit, clock
        self._day = self._today()
        self._used = 0
        self._lock = threading.Lock()

    def _today(self) -> int:
        return int(self._clock() // 86400)

    def _roll(self) -> None:
        today = self._today()
        if today != self._day:
            self._day, self._used = today, 0

    def available(self) -> bool:
        if self.limit <= 0:
            return True
        with self._lock:
            self._roll()
            return self._used < self.limit

    def record(self) -> None:
        if self.limit <= 0:
            return
        with self._lock:
            self._roll()
            self._used += 1

    def snapshot(self) -> dict:
        with self._lock:
            self._roll()
            if self.limit <= 0:
                return {"enabled": False, "limit": 0, "used": self._used, "remaining": None}
            return {"enabled": True, "limit": self.limit, "used": self._used,
                    "remaining": max(0, self.limit - self._used)}
