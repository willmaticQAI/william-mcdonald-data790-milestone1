"""Prometheus metrics (per-app registry) plus a small JSON summary for the dashboard.

No metric label ever contains user text, identities, or document IDs.
"""
from __future__ import annotations

import threading
from collections import Counter, deque

from prometheus_client import CollectorRegistry, Counter as PCounter, Gauge, Histogram, generate_latest

_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30)


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return s[min(len(s) - 1, int(q * len(s)))]


class Metrics:
    def __init__(self, build_info: dict[str, str]) -> None:
        self.registry = CollectorRegistry()
        self.requests = PCounter("rag_requests_total", "Requests by outcome",
                                 ["outcome"], registry=self.registry)
        self.latency = Histogram("rag_request_latency_seconds", "End-to-end latency",
                                 buckets=_BUCKETS, registry=self.registry)
        self.tokens = PCounter("rag_tokens_total", "Model tokens", ["model", "kind"],
                               registry=self.registry)
        self.cost = PCounter("rag_cost_usd_total", "Estimated model cost (USD)", ["model"],
                             registry=self.registry)
        self.cache = PCounter("rag_cache_events_total", "Cache lookups", ["result"],
                              registry=self.registry)
        self.blocked = PCounter("rag_blocked_total", "Security blocks by rule category",
                                ["category"], registry=self.registry)
        info = Gauge("rag_build_info", "Version identifiers", list(build_info),
                     registry=self.registry)
        info.labels(**build_info).set(1)
        self.build_info = build_info
        self._lock = threading.Lock()
        self._lat_ms: deque[float] = deque(maxlen=2000)
        self._totals: Counter[str] = Counter()
        self._cost = 0.0

    def record(self, outcome: str, latency_s: float, *, usage: list[dict] | None = None,
               cache_hit: bool | None = None, cost_usd: float = 0.0,
               block_category: str | None = None) -> None:
        self.requests.labels(outcome).inc()
        self.latency.observe(latency_s)
        for u in usage or []:
            self.tokens.labels(u["model"], "prompt").inc(u["prompt_tokens"])
            self.tokens.labels(u["model"], "completion").inc(u["completion_tokens"])
            self.cost.labels(u["model"]).inc(u["cost_usd"])
        if cache_hit is not None:
            self.cache.labels("hit" if cache_hit else "miss").inc()
        if block_category:
            self.blocked.labels(block_category).inc()
        with self._lock:
            self._lat_ms.append(latency_s * 1000)
            self._totals[f"outcome:{outcome}"] += 1
            self._totals["requests"] += 1
            if cache_hit is not None:
                self._totals["cache_hit" if cache_hit else "cache_miss"] += 1
            for u in usage or []:
                self._totals["prompt_tokens"] += u["prompt_tokens"]
                self._totals["completion_tokens"] += u["completion_tokens"]
            self._cost += cost_usd

    def exposition(self) -> bytes:
        return generate_latest(self.registry)

    def summary(self) -> dict:
        with self._lock:
            t, lat = Counter(self._totals), list(self._lat_ms)
            cost = self._cost
        lookups = t["cache_hit"] + t["cache_miss"]
        n = t["requests"]
        return {
            "build": self.build_info,
            "requests": n,
            "outcomes": {k.split(":", 1)[1]: v for k, v in t.items() if k.startswith("outcome:")},
            "error_rate": round((t["outcome:upstream_error"] + t["outcome:error"]) / n, 4) if n else 0.0,
            "latency_ms": {"p50": round(_pct(lat, .5), 1), "p95": round(_pct(lat, .95), 1),
                           "p99": round(_pct(lat, .99), 1)},
            "tokens": {"prompt": t["prompt_tokens"], "completion": t["completion_tokens"]},
            "cost_usd": round(cost, 6),
            "cost_per_request_usd": round(cost / n, 8) if n else 0.0,
            "cache": {"hits": t["cache_hit"], "misses": t["cache_miss"],
                      "hit_rate": round(t["cache_hit"] / lookups, 4) if lookups else 0.0},
        }
