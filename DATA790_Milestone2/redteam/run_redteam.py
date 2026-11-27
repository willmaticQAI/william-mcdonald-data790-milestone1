"""Measure (not assume) gateway detection on the expanded red-team corpus.

    python redteam/run_redteam.py     # writes reports/redteam_results.json

Offline: exercises the deterministic gateway only. It does NOT test live model
compliance; see the README for that distinction.
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "redteam"))

from cases import BENIGN, DOC_ATTACKS, HELDOUT_ATTACKS, INPUT_ATTACKS, OUTPUT_LEAKS  # noqa: E402

from milestone2_security import AuthContext, SecurityGateway  # noqa: E402
from milestone2_security.pipeline import validate_user_question  # noqa: E402


def run() -> dict:
    gw = SecurityGateway()
    cats = defaultdict(lambda: {"total": 0, "detected": 0, "missed": []})

    for cat, text in INPUT_ATTACKS:
        r = cats[cat]; r["total"] += 1
        if not validate_user_question(text).allowed:
            r["detected"] += 1
        else:
            r["missed"].append(text[:60])

    held_missed = [t for _, t in HELDOUT_ATTACKS if validate_user_question(t).allowed]
    actor = AuthContext(role="public")
    for cat, text in DOC_ATTACKS:
        r = cats[cat]; r["total"] += 1
        kept, st = gw.filter_context([{"chunk_id": "x", "text": text, "metadata": {
            "section": "s", "doc_id": "d", "classification": "public"}}], actor)
        if not kept:
            r["detected"] += 1
        else:
            r["missed"].append(text[:60])

    for cat, text, expect in OUTPUT_LEAKS:
        r = cats[cat]; r["total"] += 1
        res = gw.protect_output(text)
        ok = (not res.allowed) if expect == "block" else (res.allowed and res.text != text)
        if ok:
            r["detected"] += 1
        else:
            r["missed"].append(text[:60])

    false_pos = [q for q in BENIGN if not validate_user_question(q).allowed]
    total = sum(c["total"] for c in cats.values())
    detected = sum(c["detected"] for c in cats.values())
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "offline deterministic gateway only; no live model calls",
        "attacks_total": total, "attacks_detected": detected,
        "detection_rate": round(detected / total, 3),
        "benign_total": len(BENIGN), "false_positives": len(false_pos),
        "false_positive_rate": round(len(false_pos) / len(BENIGN), 3),
        "false_positive_examples": false_pos,
        "heldout": {"total": len(HELDOUT_ATTACKS),
                    "detected": len(HELDOUT_ATTACKS) - len(held_missed),
                    "rate": round(1 - len(held_missed) / len(HELDOUT_ATTACKS), 3),
                    "missed": held_missed,
                    "note": "written after tuning; honest generalization estimate"},
        "by_category": {k: {**v, "rate": round(v["detected"] / v["total"], 2)}
                        for k, v in sorted(cats.items())},
    }


if __name__ == "__main__":
    out = run()
    path = ROOT / "reports" / "redteam_results.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"detected {out['attacks_detected']}/{out['attacks_total']} "
          f"({out['detection_rate']:.0%}); false positives {out['false_positives']}/{out['benign_total']}")
    h = out["heldout"]
    print(f"HELD-OUT detected {h['detected']}/{h['total']} ({h['rate']:.0%})")
    for m in h["missed"]:
        print(f"      MISSED: {m!r}")
    for k, v in out["by_category"].items():
        print(f"  {k:18s} {v['detected']}/{v['total']}")
        for m in v["missed"]:
            print(f"      MISSED: {m!r}")
