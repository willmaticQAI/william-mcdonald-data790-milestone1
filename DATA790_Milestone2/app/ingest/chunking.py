"""Three chunking strategies, compared on retrieval quality in eval/chunking_compare.py.

fixed    character windows over the concatenated records (the naive baseline; cuts through records)
record   consecutive records packed up to ~600 characters, never splitting a record, with a context header
section  the same packing up to ~2400 characters (bigger context per chunk, fewer chunks)
"""
from __future__ import annotations

from .types import Chunk, Document

STRATEGIES = {
    "fixed": {"size": 600, "overlap": 100},
    "record": {"size": 600},
    "section": {"size": 2400},
}


def _pack(records: list[str], limit: int) -> list[list[str]]:
    groups: list[list[str]] = []
    cur: list[str] = []
    size = 0
    for r in records:
        if cur and size + len(r) + 1 > limit:
            groups.append(cur)
            cur, size = [], 0
        cur.append(r)
        size += len(r) + 1
    if cur:
        groups.append(cur)
    return groups


def _windows(text: str, size: int, overlap: int) -> list[str]:
    out, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end == len(text):
            break
        start = end - overlap
    return out


def chunk_documents(docs: list[Document], strategy: str) -> list[Chunk]:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown chunking strategy {strategy!r}; choose from {sorted(STRATEGIES)}")
    cfg = STRATEGIES[strategy]
    chunks: list[Chunk] = []
    for doc in docs:
        meta = {"doc_id": doc.doc_id, "doc_type": doc.doc_type, "section": doc.kind, "kind": doc.kind,
                "season": doc.season, "source": doc.source, "classification": doc.classification,
                "heading": doc.heading}
        if strategy == "fixed":
            pieces = _windows("\n".join(doc.records), cfg["size"], cfg["overlap"])
        else:
            pieces = [f"[{doc.heading}]\n" + "\n".join(g) for g in _pack(doc.records, cfg["size"])]
        for i, text in enumerate(pieces):
            chunks.append(Chunk(chunk_id=f"{doc.doc_id}#{i}", text=text, metadata={**meta, "chunk_index": i}))
    return chunks
