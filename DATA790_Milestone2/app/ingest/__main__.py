"""CLI: python -m app.ingest stats | build

stats   load data/football and print document / record / chunk counts per file type and strategy
build   chunk, embed (needs the model gateway) and write the index artifact to ./index
"""
from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

from . import STRATEGIES, chunk_documents, load_corpus

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m app.ingest")
    ap.add_argument("command", choices=["stats", "build"])
    ap.add_argument("--data", default=str(ROOT / "data" / "football"))
    ap.add_argument("--strategy", default="record", choices=sorted(STRATEGIES))
    ap.add_argument("--out", default=str(ROOT / "index"))
    a = ap.parse_args()
    docs = load_corpus(Path(a.data))
    if a.command == "stats":
        by = collections.Counter(d.doc_type for d in docs)
        print(f"{len(docs)} documents, {sum(len(d.records) for d in docs)} records; by file type: {dict(by)}")
        for s in STRATEGIES:
            ch = chunk_documents(docs, s)
            print(f"  {s:8s} {len(ch):5d} chunks, mean {sum(len(c.text) for c in ch) / len(ch):.0f} chars")
        return
    from ..config import Settings
    from ..index_build import build_and_save
    sys.exit(build_and_save(Settings.from_env(), docs, a.strategy, Path(a.out)))


if __name__ == "__main__":
    main()
