"""Document ingestion: load JSON / Markdown / CSV / HTML files, chunk them, embed and index them."""
from .chunking import STRATEGIES, chunk_documents
from .loaders import load_corpus
from .types import Chunk, Document

__all__ = ["STRATEGIES", "chunk_documents", "load_corpus", "Chunk", "Document"]
