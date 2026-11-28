"""Daily usage cap: counts real-model queries per UTC day; cache hits are free."""
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.usage import DailyCap


def test_daily_cap_rolls_over_at_utc_midnight():
    now = [1_000_000.0]
    cap = DailyCap(2, clock=lambda: now[0])
    cap.record(); cap.record()
    assert not cap.available() and cap.snapshot()["remaining"] == 0
    now[0] += 86400
    assert cap.available() and cap.snapshot()["used"] == 0


def test_cap_disabled_by_default():
    cap = DailyCap(0)
    for _ in range(5):
        cap.record()
    assert cap.available() and cap.snapshot()["enabled"] is False


def test_query_blocked_after_cap_and_visible_in_ready(llm):
    settings = Settings(api_key="test", daily_query_cap=2, cache_enabled=False, rate_limit_per_min=0)
    with TestClient(create_app(settings, llm)) as c:
        body = {"question": "Why use overlap when chunking?"}
        assert c.post("/query", json=body).status_code == 200
        assert c.post("/query", json=body).status_code == 200
        r = c.post("/query", json=body)
        assert r.status_code == 429 and r.json()["detail"]["error"] == "daily_limit_reached"
        usage = c.get("/ready").json()["daily_usage"]
        assert usage == {"enabled": True, "limit": 2, "used": 2, "remaining": 0}
