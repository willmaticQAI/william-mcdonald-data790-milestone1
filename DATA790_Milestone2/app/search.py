"""Hybrid retrieval: BM25 keyword scores + dense vector similarity, fused with reciprocal rank
fusion (RRF). Brute-force numpy search is exact and fast at this corpus size (a few thousand chunks).

Access control is applied BEFORE scoring: a chunk the caller may not see is never ranked, so it can
never influence which permitted chunks are returned.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from .ingest.types import Chunk

_TOKEN = re.compile(r"[a-z0-9]+")
MODES = ("hybrid", "dense", "bm25")


def _stem(word: str) -> str:
    """Minimal plural stemming so "wins"/"win" and "losses"/"loss" match."""
    if len(word) > 4 and word.endswith("sses"):
        return word[:-2]
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text: str) -> list[str]:
    return [_stem(w) for w in _TOKEN.findall(text.lower())]


class BM25:
    def __init__(self, docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.dl = [len(t) for t in docs_tokens]
        self.avgdl = (sum(self.dl) / len(self.dl)) if self.dl else 0.0
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, toks in enumerate(docs_tokens):
            for term, tf in Counter(toks).items():
                self.postings[term].append((i, tf))
        n = len(docs_tokens)
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.postings.items()}

    def scores(self, query_tokens: list[str], allowed: set[int]) -> dict[int, float]:
        out: dict[int, float] = defaultdict(float)
        for term in set(query_tokens):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in self.postings[term]:
                if i in allowed:
                    norm = self.k1 * (1 - self.b + self.b * self.dl[i] / (self.avgdl or 1))
                    out[i] += idf * tf * (self.k1 + 1) / (tf + norm)
        return out


@dataclass
class Hit:
    chunk: Chunk
    score: float
    distance: float          # 1 - cosine similarity to the query (lower = closer)
    dense_rank: int | None
    bm25_rank: int | None


class HybridIndex:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray | None) -> None:
        self.chunks = chunks
        if vectors is not None:
            v = vectors.astype(np.float32)
            v /= (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
            self.vectors = v
        else:
            self.vectors = None
        self.bm25 = BM25([tokenize(c.text) for c in chunks])
        self.seasons = {c.metadata["season"] for c in chunks if c.metadata.get("season") is not None}

    def __len__(self) -> int:
        return len(self.chunks)

    def search(self, query: str, query_vec: list[float] | None, k: int,
               permit: Callable[[dict], bool], mode: str = "hybrid", pool: int = 40,
               rrf_k: int = 60) -> list[Hit]:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        allowed = {i for i, c in enumerate(self.chunks) if permit(c.metadata)}
        if not allowed:
            return []
        sims: dict[int, float] = {}
        if self.vectors is not None and query_vec is not None and mode != "bm25":
            q = np.asarray(query_vec, dtype=np.float32)
            q /= (np.linalg.norm(q) + 1e-9)
            idx = np.fromiter(allowed, dtype=np.int64)
            for i, s in zip(idx.tolist(), (self.vectors[idx] @ q).tolist()):
                sims[i] = s
        dense_order = sorted(sims, key=sims.get, reverse=True)[:pool]
        bm = self.bm25.scores(tokenize(query), allowed) if mode != "dense" else {}
        bm_order = sorted(bm, key=bm.get, reverse=True)[:pool]
        dense_rank = {i: r for r, i in enumerate(dense_order, 1)}
        bm_rank = {i: r for r, i in enumerate(bm_order, 1)}
        fused: dict[int, float] = defaultdict(float)
        for ranks in (dense_rank, bm_rank):
            for i, r in ranks.items():
                fused[i] += 1.0 / (rrf_k + r)
        top = sorted(fused, key=lambda i: (-fused[i], i))[:k]
        return [Hit(self.chunks[i], fused[i], 1.0 - sims.get(i, 0.0), dense_rank.get(i), bm_rank.get(i))
                for i in top]

    # ---- persistence (the artifact built by `python -m app.ingest build`)
    def save(self, directory: Path, manifest: dict) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / "chunks.jsonl").open("w", encoding="utf-8") as f:
            for c in self.chunks:
                f.write(json.dumps({"chunk_id": c.chunk_id, "text": c.text, "metadata": c.metadata}) + "\n")
        if self.vectors is not None:
            np.savez_compressed(directory / "vectors.npz", v=self.vectors.astype(np.float16))
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    @classmethod
    def load(cls, directory: Path) -> tuple["HybridIndex", dict]:
        manifest = json.loads((directory / "manifest.json").read_text())
        chunks = [Chunk(**json.loads(line)) for line in (directory / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
        vec_path = directory / "vectors.npz"
        vectors = np.load(vec_path)["v"] if vec_path.exists() else None
        return cls(chunks, vectors), manifest
