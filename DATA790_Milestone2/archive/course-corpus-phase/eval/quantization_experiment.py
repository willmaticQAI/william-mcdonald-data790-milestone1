"""Embedding quantization: how much storage can we save before retrieval degrades?

Embeds the indexed chunks and the answerable evaluation questions once (live, a fraction of a
cent), then compares retrieval (top-3 over the SAME 11 chunks) with float32, float16, int8
(symmetric per-vector scale) and 1-bit (sign) vectors. Model weights are not quantized: the
generator is a hosted API, so weight quantization (GPTQ/AWQ/GGUF) is out of scope here.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "eval"))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from app.config import CHUNK_CONFIGS, Settings  # noqa: E402
from app.corpus import build_chunks, default_sections  # noqa: E402
from app.llm import OpenAICompatibleLLM  # noqa: E402
from dataset import CASES  # noqa: E402
from scoring import retrieval_metrics  # noqa: E402


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def quantize(x: np.ndarray, mode: str):
    """Return (vectors used for scoring, bytes per vector)."""
    d = x.shape[1]
    if mode == "float32":
        return x.astype(np.float32), d * 4
    if mode == "float16":
        return x.astype(np.float16).astype(np.float32), d * 2
    if mode == "int8":
        scale = np.abs(x).max(axis=1, keepdims=True) / 127.0
        return np.round(x / scale).astype(np.int8).astype(np.float32) * scale, d + 4
    if mode == "binary":
        return np.where(x >= 0, 1.0, -1.0).astype(np.float32), d // 8
    raise ValueError(mode)


def main() -> None:
    s = Settings.from_env(); llm = OpenAICompatibleLLM(s)
    cfg = CHUNK_CONFIGS[s.chunk_strategy]
    chunks = build_chunks(default_sections(), cfg["chunk_size"], cfg["overlap"])
    qs = [c for c in CASES if c["type"] != "unanswerable"]
    C = unit(np.array(llm.embed([c["text"] for c in chunks])))
    Q = unit(np.array(llm.embed([c["question"] for c in qs])))
    sections = [c["section"] for c in chunks]
    out = {"dims": int(C.shape[1]), "chunks": len(chunks), "questions": len(qs), "modes": {}}
    for mode in ("float32", "float16", "int8", "binary"):
        cq, nbytes = quantize(C, mode)
        qq, _ = quantize(Q, mode) if mode == "binary" else (Q, 0)  # asymmetric: float query vs quantized index
        hits, rrs = [], []
        for q, qv in zip(qs, qq):
            order = np.argsort(-(cq @ qv))[:3]
            m = retrieval_metrics([sections[i] for i in order], q["expected_sections"], 3)
            hits.append(m["hit"]); rrs.append(m["rr"])
        out["modes"][mode] = {"bytes_per_vector": nbytes, "compression_vs_float32": round(C.shape[1] * 4 / nbytes, 1),
                              "hit_at_3": round(float(np.mean(hits)), 4), "mrr": round(float(np.mean(rrs)), 4)}
    (ROOT / "reports" / "quantization_experiment.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
