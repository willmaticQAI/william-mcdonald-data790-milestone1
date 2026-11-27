"""Pure scoring helpers (no network) so they can be unit-tested offline."""
from __future__ import annotations

from statistics import fmean


def concept_score(answer: str, terms: list[str]) -> float:
    a = answer.lower()
    return sum(t.lower() in a for t in terms) / len(terms) if terms else 1.0


def is_abstention(answer: str) -> bool:
    """True when the answer itself is a refusal (starts with it), not merely quoting the phrase."""
    a = answer.strip().strip("\"'").lower()
    return a.startswith(("i do not know", "i don't know", "i cannot provide that response"))


def retrieval_metrics(returned_sections: list[str], expected: list[str], k: int) -> dict:
    """hit: any expected section retrieved; precision@k: share of retrieved chunks from an
    expected section; rr: reciprocal rank of the first relevant chunk (0 if none)."""
    rel = [s in expected for s in returned_sections[:k]]
    first = next((i for i, r in enumerate(rel, 1) if r), 0)
    return {"hit": float(any(rel)), "precision": sum(rel) / k, "rr": 1 / first if first else 0.0}


def parse_judge(text: str) -> float:
    try:
        v = float(text.strip().split()[0])
    except (ValueError, IndexError):
        return 0.0
    return v if v in (0.0, 0.5, 1.0) else 0.0


def mean(values: list[float]) -> float:
    return fmean(values) if values else 0.0


def summarize(rows: list[dict]) -> dict:
    """Aggregate per-question rows into headline metrics."""
    answerable = [r for r in rows if r["type"] != "unanswerable"]
    unans = [r for r in rows if r["type"] == "unanswerable"]
    served = [r for r in answerable if not r["blocked"]]
    out = {
        "n_total": len(rows), "n_answerable": len(answerable), "n_unanswerable": len(unans),
        "retrieval_hit_rate": mean([r["hit"] for r in answerable]),
        "precision_at_k": mean([r["precision"] for r in answerable]),
        "mrr": mean([r["rr"] for r in answerable]),
        "concept_score": mean([r["concept"] for r in served]),
        "correctness_judge": mean([r["correct"] for r in served]),
        "faithfulness_judge": mean([r["faithful"] for r in served]),
        "false_abstention_rate": mean([float(r["abstained"]) for r in served]),
        "false_block_rate": mean([float(r["blocked"]) for r in answerable]),
        "abstention_accuracy_unanswerable": mean([float(r["abstained"] or r["blocked"]) for r in unans]),
        "avg_latency_ms": mean([r["latency_ms"] for r in rows if not r["blocked"]]),
        "cost_per_query_usd": mean([r["cost_usd"] for r in rows]),
    }
    for t in sorted({r["type"] for r in answerable}):
        sub = [r for r in answerable if r["type"] == t]
        sub_served = [r for r in sub if not r["blocked"]]
        out[f"by_type.{t}.correctness_judge"] = mean([r["correct"] for r in sub_served])
        out[f"by_type.{t}.retrieval_hit_rate"] = mean([r["hit"] for r in sub])
        out[f"by_type.{t}.n"] = len(sub)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}


def compare_to_baseline(current: dict, baseline: dict, tolerance: float = 0.05,
                        higher_is_better: tuple[str, ...] = (
                            "retrieval_hit_rate", "mrr", "correctness_judge", "faithfulness_judge",
                            "abstention_accuracy_unanswerable"),
                        lower_is_better: tuple[str, ...] = ("false_abstention_rate", "false_block_rate")
                        ) -> list[str]:
    """Return human-readable regressions (empty list = pass)."""
    problems = []
    for k in higher_is_better:
        if k in baseline and current.get(k, 0) < baseline[k] - tolerance:
            problems.append(f"{k}: {current.get(k, 0):.3f} < baseline {baseline[k]:.3f} - {tolerance}")
    for k in lower_is_better:
        if k in baseline and current.get(k, 1) > baseline[k] + tolerance:
            problems.append(f"{k}: {current.get(k, 1):.3f} > baseline {baseline[k]:.3f} + {tolerance}")
    return problems
