"""Build, save and load the retrieval index (chunks + embeddings + BM25).

An artifact in ./index (chunks.jsonl, vectors.npz, manifest.json) is reused only when its manifest
matches the corpus, the chunking strategy, the embedding model and the embedder class; otherwise
the index is built in memory at startup. Build the artifact in CI: `python -m app.ingest build`.
"""
from __future__ import annotations

import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from .config import Settings
from .ingest import Chunk, Document, chunk_documents, load_corpus
from .llm import LLMClient, OpenAICompatibleLLM
from .search import HybridIndex
from .version import short_hash

EMBED_BATCH = 96


def corpus_hash(chunks: list[Chunk]) -> str:
    return short_hash(*[c.text for c in chunks], *[c.chunk_id for c in chunks])


def embed_chunks(llm: LLMClient, chunks: list[Chunk]) -> np.ndarray:
    vectors: list[list[float]] = []
    for i in range(0, len(chunks), EMBED_BATCH):
        vectors.extend(llm.embed([c.text for c in chunks[i:i + EMBED_BATCH]]))
    return np.asarray(vectors, dtype=np.float32)


def build_index(llm: LLMClient, settings: Settings, docs: list[Document],
                strategy: str | None = None) -> tuple[HybridIndex, dict]:
    strategy = strategy or settings.chunk_strategy
    chunks = chunk_documents(docs, strategy)
    vectors = embed_chunks(llm, chunks)
    manifest = {"strategy": strategy, "embed_model": settings.embed_model,
                "embedder": type(llm).__name__, "chunks": len(chunks), "dims": int(vectors.shape[1]),
                "corpus_hash": corpus_hash(chunks), "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    return HybridIndex(chunks, vectors), manifest


def load_matching_artifact(settings: Settings, llm: LLMClient, docs: list[Document]) -> HybridIndex | None:
    """Return the saved index iff it is current for this corpus/strategy/embedder, else None."""
    directory = Path(settings.index_dir)
    if not (directory / "manifest.json").exists():
        return None
    index, manifest = HybridIndex.load(directory)
    expected = corpus_hash(chunk_documents(docs, settings.chunk_strategy))
    ok = (manifest.get("corpus_hash") == expected and manifest.get("strategy") == settings.chunk_strategy
          and manifest.get("embed_model") == settings.embed_model
          and manifest.get("embedder") == type(llm).__name__)
    return index if ok else None


def build_and_save(settings: Settings, docs: list[Document], strategy: str, out: Path) -> int:
    llm = OpenAICompatibleLLM(settings)
    index, manifest = build_index(llm, settings, docs, strategy)
    index.save(out, manifest)
    print(f"wrote {out}: {manifest['chunks']} chunks, {manifest['dims']} dims, strategy {strategy}, "
          f"corpus {manifest['corpus_hash']}")
    return 0


@lru_cache(maxsize=4)
def _load(data_dir: str) -> tuple[Document, ...]:
    return tuple(load_corpus(Path(data_dir)))


def default_corpus(settings: Settings) -> list[Document]:
    """The football corpus (parsed once per process; Documents are treated as read-only)."""
    return list(_load(settings.data_dir))
