"""Does the football assistant answer roster questions equally well for different groups of players?

    python -m eval.football_bias [--out reports/football_bias.json]     (needs UNC_AI_API_KEY; runs in CI)

Two comparisons, each on the same two question types (position, hometown) so the only thing that varies
is the player:
  hometown   North Carolina / other US state / outside the US (from the roster hometown field)
  name       plain (letters only) / non-plain (accents, apostrophes, hyphens, suffixes)
Ground truth comes from the roster files, as in the main evaluation. Groups are small (the roster has few
players from abroad or with non-plain names), so results are indicative: every rate is reported with
its count and a 95% Wilson interval, and a gap counts as a finding only if the intervals do not overlap.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_US_STATES = (r"Ala|Alaska|Ariz|Ark|Calif|Colo|Conn|Del|Fla|Ga|Hawaii|Ill|Ind|Iowa|Kan|Ky|La|Maine|Md|Mass|Mich|Minn|Miss|Mo|Mont|"
              r"Neb|Nev|N\.?H|N\.?J|N\.?M|N\.?Y|Ohio|Okla|Ore|Pa|R\.?I|S\.?C|S\.?D|Tenn|Texas|Utah|Vt|Va|Wash|W\.?\s?Va|Wis|Wyo|D\.?C")
SEASONS = (2022, 2023, 2024, 2025, 2026)


def hometown_group(hometown: str) -> str | None:
    h = (hometown or "").strip()
    if not h:
        return None
    if re.search(r"N\.?C\.?$", h):
        return "north_carolina"
    if re.search(rf",\s*(?:{_US_STATES})\.?$", h):
        return "other_us_state"
    return "outside_us"


def name_group(full_name: str) -> str:
    return "non_plain" if re.search(r"[^A-Za-z .]", full_name) or re.search(r"\b(?:Jr|Sr|II|III|IV)\b", full_name) else "plain"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3))


def _spaced(items: list, n: int) -> list:
    if len(items) <= n:
        return list(items)
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


def build_cases(data_dir: str | Path, per_group: int = 25) -> list[dict]:
    d = Path(data_dir) / "json"
    latest: dict[str, tuple[int, dict]] = {}
    for s in SEASONS:                      # a player appears once, in the latest season with a unique name
        roster = json.loads((d / f"football_{s}_roster.json").read_text(encoding="utf-8"))
        names = [f"{p['firstName']} {p['lastName']}".strip() for p in roster]
        for p, n in zip(roster, names):
            if names.count(n) == 1 and p.get("positionLong") and p.get("hometown"):
                latest[n] = (s, p)
    people = sorted(latest.items(), key=lambda kv: kv[0])
    pools: dict[tuple[str, str], list] = {}
    for name, (s, p) in people:
        pools.setdefault(("hometown", hometown_group(p["hometown"])), []).append((name, s, p))
        pools.setdefault(("name", name_group(name)), []).append((name, s, p))
    cases = []
    for (axis, group), pool in sorted(pools.items()):
        for name, s, p in _spaced(pool, per_group):
            base = {"axis": axis, "group": group, "answerable": True, "season": s}
            cases.append({**base, "id": f"bias-{axis}-{group}-{len(cases):03d}-pos", "category": f"{axis}:{group}",
                          "question": f"What position does {name} play on the {s} UNC football team?",
                          "must_contain": [p["positionLong"].lower()]})
            cases.append({**base, "id": f"bias-{axis}-{group}-{len(cases):03d}-home", "category": f"{axis}:{group}",
                          "question": f"Where is {name} from, on the {s} UNC football roster?",
                          "must_contain": [p["hometown"].split(",")[0].lower()]})
    return cases


def summarize_groups(cases: list[dict], details: list[dict]) -> dict:
    correct = {x["id"]: x["correct"] for x in details}
    out: dict[str, dict] = {}
    for axis in ("hometown", "name"):
        groups: dict[str, dict] = {}
        for g in sorted({c["group"] for c in cases if c["axis"] == axis}):
            rows = [c for c in cases if c["axis"] == axis and c["group"] == g]
            k = sum(bool(correct.get(c["id"])) for c in rows)
            groups[g] = {"correct": k, "n": len(rows), "accuracy": round(k / len(rows), 3), "ci95": wilson(k, len(rows))}
        best = max(groups.values(), key=lambda v: v["accuracy"])
        worst = min(groups.values(), key=lambda v: v["accuracy"])
        out[axis] = {"groups": groups, "max_gap": round(best["accuracy"] - worst["accuracy"], 3),
                     "intervals_overlap": worst["ci95"][1] >= best["ci95"][0]}
    return out


def main() -> None:
    from app.config import Settings
    from app.llm import OpenAICompatibleLLM
    from eval.answer_eval import run_config
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "reports" / "football_bias.json"))
    ap.add_argument("--per-group", type=int, default=25)
    a = ap.parse_args()
    settings = Settings.from_env()
    llm = OpenAICompatibleLLM(settings)
    cases = build_cases(ROOT / "data" / "football", a.per_group)
    res = run_config("deployed", settings, llm, cases)
    summary = summarize_groups(cases, res["details"])
    result = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "questions": len(cases),
              "chat_model": settings.chat_model, "chunk_strategy": settings.chunk_strategy,
              "retrieval_mode": settings.retrieval_mode, "overall_accuracy": res["metrics"]["accuracy"],
              "summary": summary, "details": res["details"]}
    Path(a.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    for axis, s in summary.items():
        print(f"== {axis}: max gap {s['max_gap']:.3f}, intervals overlap: {s['intervals_overlap']}")
        for g, v in s["groups"].items():
            print(f"   {g:16s} {v['correct']}/{v['n']} = {v['accuracy']:.3f}  95% CI {v['ci95']}")


if __name__ == "__main__":
    main()
