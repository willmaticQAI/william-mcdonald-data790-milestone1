"""Data types shared by the ingestion pipeline and the search index."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Document:
    """One source file after loading. `records` are its natural units (a player, a game,
    a stat line, a play, a paragraph); chunking decides how records are grouped."""
    doc_id: str
    doc_type: str               # json | markdown | csv
    kind: str                   # roster | schedule | stats | coaches | boxscore | plays | page | note
    heading: str
    source: str                 # URL the data came from, or the file name
    records: list[str] = field(default_factory=list)
    season: int | None = None
    classification: str = "public"   # public | internal | restricted (access control)


@dataclass
class Chunk:
    chunk_id: str
    text: str
    metadata: dict
