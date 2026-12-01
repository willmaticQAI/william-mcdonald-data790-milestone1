"""Pure scoring helpers (no network) so they can be unit-tested offline."""
from __future__ import annotations

from statistics import fmean


def mean(values: list[float]) -> float:
    return fmean(values) if values else 0.0


def is_abstention(answer: str) -> bool:
    """True when the answer itself is a refusal (starts with it), not merely quoting the phrase."""
    a = answer.strip().strip("\"'").lower()
    return a.startswith(("i do not know", "i don't know", "i cannot provide that response"))


def contains_all(answer: str, must_contain: list[str]) -> bool:
    a = answer.lower().replace(",", "")
    return all(t.lower().replace(",", "") in a for t in must_contain)


def score_row(case: dict, answer: str, blocked: bool) -> dict:
    """An answerable question is correct only if it was answered (not blocked, not refused) with every
    required string; an unanswerable one is correct if the system declined (a guard block counts)."""
    abstained = is_abstention(answer)
    if case["answerable"]:
        correct = (not blocked) and (not abstained) and contains_all(answer, case["must_contain"])
    else:
        correct = blocked or abstained
    return {"category": case["category"], "answerable": case["answerable"], "correct": correct,
            "abstained": abstained, "blocked": blocked}


def summarize(rows: list[dict]) -> dict:
    ans = [r for r in rows if r["answerable"]]
    un = [r for r in rows if not r["answerable"]]
    out = {
        "n": len(rows), "n_answerable": len(ans), "n_unanswerable": len(un),
        "accuracy": mean([float(r["correct"]) for r in rows]),
        "answerable_accuracy": mean([float(r["correct"]) for r in ans]),
        "decline_accuracy": mean([float(r["correct"]) for r in un]),
        "false_decline_rate": mean([float(r["abstained"] and not r["blocked"]) for r in ans]),
        "false_block_rate": mean([float(r["blocked"]) for r in ans]),
        "avg_latency_ms": mean([r["latency_ms"] for r in rows if "latency_ms" in r]),
        "avg_cost_usd": mean([r["cost_usd"] for r in rows if "cost_usd" in r]),
        "avg_tokens": mean([r["tokens"] for r in rows if "tokens" in r]),
    }
    out["by_category"] = {c: round(mean([float(r["correct"]) for r in rows if r["category"] == c]), 3)
                          for c in sorted({r["category"] for r in rows})}
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}


def compare_to_baseline(current: dict, baseline: dict, tolerance: float = 0.05) -> list[str]:
    """Regression gate: human-readable problems (empty list = pass)."""
    problems = []
    for k in ("accuracy", "answerable_accuracy", "decline_accuracy"):
        if k in baseline and current.get(k, 0) < baseline[k] - tolerance:
            problems.append(f"{k}: {current.get(k, 0):.3f} < baseline {baseline[k]:.3f} - {tolerance}")
    for k in ("false_decline_rate", "false_block_rate"):
        if k in baseline and current.get(k, 1) > baseline[k] + tolerance:
            problems.append(f"{k}: {current.get(k, 1):.3f} > baseline {baseline[k]:.3f} + {tolerance}")
    return problems
