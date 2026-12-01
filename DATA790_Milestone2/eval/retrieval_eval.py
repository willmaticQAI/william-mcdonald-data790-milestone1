"""Retrieval quality: chunking strategy x search mode, on the football question set.

    python -m eval.retrieval_eval --offline      # BM25 only, no model calls
    python -m eval.retrieval_eval                # also dense + hybrid (needs UNC_AI_API_KEY; runs in CI)

A retrieved chunk is a hit when it holds the answer (see eval/football_dataset.py). Reports hit@k and
MRR over the answerable questions, per strategy, mode and question category.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402
from app.index_build import default_corpus, embed_chunks  # noqa: E402
from app.ingest import STRATEGIES, chunk_documents  # noqa: E402
from app.rag import retrieve_hits  # noqa: E402
from app.search import HybridIndex  # noqa: E402
from eval.football_dataset import build_cases  # noqa: E402
from milestone2_security import AuthContext  # noqa: E402

KS = (1, 3, 5)


def is_hit(chunk, case: dict) -> bool:
    if case["season"] is not None and chunk.metadata.get("season") != case["season"]:
        return False
    text = chunk.text.lower()
    return any(all(s.lower() in text for s in alt) for alt in case["gold"])


def evaluate(index: HybridIndex, cases: list[dict], mode: str, llm=None) -> dict:
    actor = AuthContext(role="public")
    rows = []
    for c in cases:
        qvec = llm.embed([c["question"]])[0] if (llm is not None and mode != "bm25") else None
        hits = retrieve_hits(index, c["question"], qvec, max(KS), actor, mode)
        rank = next((i for i, h in enumerate(hits, 1) if is_hit(h.chunk, c)), None)
        rows.append({"category": c["category"], "rank": rank})
    def agg(rs):
        n = len(rs)
        out = {"n": n, "mrr": round(sum((1 / r["rank"]) if r["rank"] else 0 for r in rs) / n, 3)}
        for k in KS:
            out[f"hit@{k}"] = round(sum(1 for r in rs if r["rank"] and r["rank"] <= k) / n, 3)
        return out
    cats = sorted({r["category"] for r in rows})
    return {"overall": agg(rows), "by_category": {c: agg([r for r in rows if r["category"] == c]) for c in cats}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "reports" / "retrieval_eval.json"))
    a = ap.parse_args()
    settings = Settings.from_env()
    docs = default_corpus(settings)
    cases = [c for c in build_cases(ROOT / "data" / "football") if c["answerable"]]
    llm = None
    modes = ["bm25"]
    if not a.offline:
        from app.llm import OpenAICompatibleLLM
        llm = OpenAICompatibleLLM(settings)
        modes = ["bm25", "dense", "hybrid"]
    result = {"questions": len(cases), "modes": modes, "results": {}}
    for strategy in STRATEGIES:
        chunks = chunk_documents(docs, strategy)
        index = HybridIndex(chunks, embed_chunks(llm, chunks) if llm else None)
        result["results"][strategy] = {"chunks": len(chunks)}
        for mode in modes:
            result["results"][strategy][mode] = evaluate(index, cases, mode, llm)
            o = result["results"][strategy][mode]["overall"]
            print(f"{strategy:8s} {mode:7s} chunks={len(chunks):5d}  hit@1={o['hit@1']:.3f} hit@3={o['hit@3']:.3f} "
                  f"hit@5={o['hit@5']:.3f} mrr={o['mrr']:.3f}", flush=True)
    Path(a.out).write_text(json.dumps(result, indent=2) + "\n")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
