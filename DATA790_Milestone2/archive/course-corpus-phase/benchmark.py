"""Replay the 22-question golden set through the full service and record cost,
latency, cache behavior and a keyword-quality proxy as a tracked run.

  # real measurement (needs UNC_AI_API_KEY); compare configurations:
  python scripts/benchmark.py --label baseline --no-cache
  python scripts/benchmark.py --label cache
  CHAT_MODEL_LARGE=gpt-4o python scripts/benchmark.py --label cache_router --router
  # offline smoke test of the pipeline only (numbers are SYNTHETIC, not evidence):
  python scripts/benchmark.py --label smoke --fake
"""
import argparse
import json
import statistics
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:  # pick up UNC_AI_API_KEY etc. from a local .env (never committed)
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.golden import GOLDEN_SET  # noqa: E402
from app.main import create_app  # noqa: E402
from app.rag import PROMPT_VERSION  # noqa: E402
from app.tracking import RunTracker  # noqa: E402


def keyword_score(answer: str, terms: list[str]) -> float:
    a = answer.lower()
    return sum(t.lower() in a for t in terms) / len(terms)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--router", action="store_true")
    ap.add_argument("--guard", action="store_true")
    ap.add_argument("--repeat", type=int, default=2, help="passes over the set (2nd+ exercise the cache)")
    ap.add_argument("--fake", action="store_true", help="offline fake model: SYNTHETIC numbers")
    a = ap.parse_args()

    settings = replace(Settings.from_env(), rate_limit_per_min=0, cache_enabled=not a.no_cache,
                       router_enabled=a.router, llm_guard=a.guard)
    llm = None
    if a.fake:
        sys.path.insert(0, str(ROOT / "tests_app"))
        from conftest import FakeLLM  # noqa: E402
        llm = FakeLLM()

    rows = []
    with TestClient(create_app(settings, llm)) as c:
        if c.get("/ready").status_code != 200:
            sys.exit("service not ready (set UNC_AI_API_KEY or use --fake)")
        for p in range(a.repeat):
            for item in GOLDEN_SET:
                r = c.post("/query", json={"question": item["question"]})
                d = r.json()
                rows.append({"pass": p, "status": r.status_code,
                             "cost": d.get("cost_usd", 0.0), "tokens": d.get("total_tokens", 0),
                             "ms": d.get("total_latency_ms", 0.0), "cache_hit": d.get("cache_hit", False),
                             "model": d.get("model", ""),
                             "quality": keyword_score(d.get("answer", ""), item["answer_contains"])})
        build = c.get("/ready").json()["versions"]

    ok = [r for r in rows if r["status"] == 200]
    lat = sorted(r["ms"] for r in ok)
    first = [r for r in ok if r["pass"] == 0]
    metrics = {
        "requests": len(rows), "ok": len(ok),
        "cost_per_query_usd": statistics.fmean(r["cost"] for r in ok),
        "total_cost_usd": sum(r["cost"] for r in ok),
        "avg_tokens": statistics.fmean(r["tokens"] for r in ok),
        "p50_ms": lat[len(lat) // 2], "p95_ms": lat[min(len(lat) - 1, int(.95 * len(lat)))],
        "cache_hit_rate": sum(r["cache_hit"] for r in ok) / len(ok),
        "keyword_quality_cold_pass": statistics.fmean(r["quality"] for r in first),
        "large_model_share": (sum(r["model"] == settings.chat_model_large for r in ok) / len(ok))
        if settings.chat_model_large else 0.0,
    }
    with RunTracker("golden_benchmark", a.label, ROOT / "runs") as run:
        run.log_params({"cache": not a.no_cache, "router": a.router, "guard": a.guard,
                        "repeat": a.repeat, "synthetic": a.fake, "prompt_version": PROMPT_VERSION,
                        "chat_model": settings.chat_model, "chat_model_large": settings.chat_model_large,
                        **{f"build_{k}": v for k, v in build.items()}})
        run.log_metrics(metrics)
    out = {"label": a.label, "synthetic": a.fake, "metrics": metrics}
    (ROOT / "reports" / "benchmarks" / f"{a.label}.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    if a.fake:
        print("NOTE: --fake numbers are synthetic; do not cite them as results.")


if __name__ == "__main__":
    main()
