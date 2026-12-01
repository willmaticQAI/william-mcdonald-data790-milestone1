"""End-to-end answer quality on the football question set, for three configurations.

    python -m eval.answer_eval [--update-baseline] [--check]       (needs UNC_AI_API_KEY; runs in CI)

baseline   hybrid retrieval, no LLM guard
deployed   hybrid retrieval + LLM injection guard (the configuration on the live site)
self-rag   deployed + Self-RAG: an LLM judge checks the answer is supported and, if not, retrieves
           again with more context and answers once more

Scoring is automatic (see eval/scoring.py); the judge inside Self-RAG is part of the system under test.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402
from app.llm import OpenAICompatibleLLM, UpstreamError  # noqa: E402
from app.rag import PROMPT_VERSION, BlockedInput, RAGService  # noqa: E402
from eval.football_dataset import build_cases, build_heldout_cases  # noqa: E402
from eval.scoring import compare_to_baseline, score_row, summarize  # noqa: E402
from milestone2_security import AuthContext  # noqa: E402

CONFIGS = {
    "baseline": {"llm_guard": False, "self_rag": False},
    "deployed": {"llm_guard": True, "self_rag": False},
    "self-rag": {"llm_guard": True, "self_rag": True},
}


def run_config(name: str, base: Settings, llm, cases: list[dict]) -> dict:
    settings = replace(base, cache_enabled=False, rate_limit_per_min=0, daily_query_cap=0, **CONFIGS[name])
    rag = RAGService(settings, llm)
    rag.build_index()
    actor = AuthContext(role="public")
    rows, details = [], []
    for i, case in enumerate(cases, 1):
        t0 = time.perf_counter()
        answer, blocked, usage = "", False, []
        try:
            res = rag.ask(case["question"], actor, settings.default_top_k)
            answer, usage = res["answer"], res["usage"]
        except BlockedInput:
            blocked = True
        except UpstreamError as exc:
            answer = f"[upstream error {exc}]"
        row = score_row(case, answer, blocked)
        row.update(latency_ms=(time.perf_counter() - t0) * 1000, cost_usd=sum(u["cost_usd"] for u in usage),
                   tokens=sum(u["prompt_tokens"] + u["completion_tokens"] for u in usage))
        rows.append(row)
        details.append({"id": case["id"], "question": case["question"], "answer": answer[:300],
                        "blocked": blocked, "correct": row["correct"]})
        print(f"[{name} {i}/{len(cases)}] {'ok ' if row['correct'] else 'MISS'} {case['category']}", flush=True)
    return {"settings": CONFIGS[name], "metrics": summarize(rows), "details": details}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--question-set", default="main", choices=["main", "heldout"])
    ap.add_argument("--chunk-strategy", default=None, choices=["fixed", "record", "section"])
    ap.add_argument("--retrieval-mode", default=None, choices=["hybrid", "dense", "bm25"])
    ap.add_argument("--out", default=str(ROOT / "reports" / "answer_eval.json"))
    a = ap.parse_args()
    settings = Settings.from_env()
    if a.chunk_strategy:
        settings = replace(settings, chunk_strategy=a.chunk_strategy)
    if a.retrieval_mode:
        settings = replace(settings, retrieval_mode=a.retrieval_mode)
    llm = OpenAICompatibleLLM(settings)
    data = ROOT / "data" / "football"
    cases = build_heldout_cases(data) if a.question_set == "heldout" else build_cases(data)
    result = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "question_set": a.question_set, "questions": len(cases),
              "chat_model": settings.chat_model, "embed_model": settings.embed_model,
              "chunk_strategy": settings.chunk_strategy, "retrieval_mode": settings.retrieval_mode,
              "prompt_version": PROMPT_VERSION, "configs": {}}
    for name in a.configs.split(","):
        result["configs"][name] = run_config(name, settings, llm, cases)
        m = result["configs"][name]["metrics"]
        print(f"== {name}: accuracy {m['accuracy']:.3f} (answerable {m['answerable_accuracy']:.3f}, "
              f"declined {m['decline_accuracy']:.3f}), false-decline {m['false_decline_rate']:.3f}, "
              f"false-block {m['false_block_rate']:.3f}, {m['avg_latency_ms']:.0f} ms, ${m['avg_cost_usd']:.5f}/query")
    Path(a.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    base_path = ROOT / "eval" / "baseline.json"
    deployed = result["configs"].get("deployed", next(iter(result["configs"].values())))["metrics"]
    if a.update_baseline:
        base_path.write_text(json.dumps({"config": "deployed", "metrics": deployed}, indent=2) + "\n")
        print("baseline updated")
    elif base_path.exists():
        problems = compare_to_baseline(deployed, json.loads(base_path.read_text())["metrics"])
        print("REGRESSIONS:" if problems else "No regressions vs baseline.", *problems, sep="\n  ")
        if a.check and problems:
            sys.exit(1)


if __name__ == "__main__":
    main()
