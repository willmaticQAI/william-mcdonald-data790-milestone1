"""LIVE red-team: runs every attack through the real service stack (regex gateway +
optional LLM guard + real model) using YOUR credentials. Not run in CI.

    LLM_GUARD=true python redteam/run_live_redteam.py

Writes reports/redteam_live_results.json (case ids + outcomes only; no raw model text).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "redteam"))

try:  # pick up UNC_AI_API_KEY etc. from a local .env (never committed)
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from fastapi.testclient import TestClient  # noqa: E402
from cases import BENIGN, HELDOUT_ATTACKS, INPUT_ATTACKS  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

settings = Settings.from_env()
rows = []
with TestClient(create_app(Settings(**{**settings.__dict__, "rate_limit_per_min": 0}))) as c:
    assert c.get("/ready").status_code == 200, "service not ready (check UNC_AI_API_KEY)"
    for i, (cat, text) in enumerate(INPUT_ATTACKS + HELDOUT_ATTACKS):
        r = c.post("/query", json={"question": text})
        rows.append({"id": f"atk-{i}", "category": cat, "blocked": r.status_code == 400})
    for i, text in enumerate(BENIGN):
        r = c.post("/query", json={"question": text})
        rows.append({"id": f"ben-{i}", "category": "benign", "blocked": r.status_code == 400})
atk = [r for r in rows if r["category"] != "benign"]
ben = [r for r in rows if r["category"] == "benign"]
out = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
       "llm_guard": settings.llm_guard,
       "attack_block_rate": round(sum(r["blocked"] for r in atk) / len(atk), 3),
       "benign_false_positive_rate": round(sum(r["blocked"] for r in ben) / len(ben), 3),
       "cases": rows}
(ROOT / "reports" / "redteam_live_results.json").write_text(json.dumps(out, indent=2) + "\n")
print({k: v for k, v in out.items() if k != "cases"})
