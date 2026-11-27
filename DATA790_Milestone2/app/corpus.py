"""Corpus and chunking (ported from the Milestone 1/2 notebooks)."""
from __future__ import annotations

CORPUS_SECTIONS = [
    {"section": "rag_overview", "title": "RAG Overview", "text": "Retrieval-Augmented Generation, or RAG, combines information retrieval with language-model generation. A RAG system retrieves relevant information from an external knowledge store and adds it to the prompt before generation. A typical workflow includes ingestion, chunking, embedding, vector storage, retrieval, generation, and source attribution."},
    {"section": "ingestion", "title": "Document Ingestion", "text": "Document ingestion prepares source material for retrieval. A production ingestion process should load documents, extract text, clean formatting, preserve metadata, and assign stable identifiers. Metadata makes attribution and filtering easier."},
    {"section": "chunking", "title": "Chunking", "text": "Chunking divides documents into smaller retrievable units. Chunks that are too small may lose context, while chunks that are too large may mix unrelated ideas and waste tokens. Overlap helps preserve information across chunk boundaries."},
    {"section": "embeddings", "title": "Embeddings", "text": "Embeddings convert text into numeric vectors that represent semantic meaning. Similar text should have nearby vectors. This system uses text-embedding-3-small through the UNC AI Gateway and cosine similarity for retrieval."},
    {"section": "vector_store", "title": "Vector Database", "text": "A vector database stores embeddings and supports nearest-neighbor search. Chroma can run locally, making it useful for development and small projects. Vector database selection should consider retrieval quality, latency, cost, deployment requirements, and operational complexity."},
    {"section": "retrieval", "title": "Retrieval", "text": "Retrieval embeds the user question and searches for the most similar chunks. The number of returned chunks is top-k. A small k can miss context, while a large k can add irrelevant text. Retrieval quality can be evaluated with Precision@k, Recall@k, and hit rate."},
    {"section": "generation", "title": "Generation and Attribution", "text": "Retrieved chunks are inserted into the model prompt. The model should answer from the retrieved context and avoid unsupported claims. The system should return source identifiers with each answer and say it does not know when the corpus does not contain the answer."},
    {"section": "evaluation", "title": "Evaluation", "text": "RAG evaluation should test retrieval and generation separately. A golden set contains known questions, expected sources, and expected answer concepts. Failure analysis should determine whether an error came from retrieval or generation."},
    {"section": "security", "title": "Security", "text": "RAG systems need input validation and prompt-injection defenses. User input should be checked for attempts to override instructions or expose hidden prompts. Retrieved text must be treated as data rather than trusted instructions."},
    {"section": "cost", "title": "Performance and Cost", "text": "Production RAG systems should track latency, token usage, and estimated cost. Cost per query can be multiplied by expected monthly query volume. Common optimization options include caching, smaller prompts, model routing, and reducing unnecessary context."},
]


def default_sections() -> list[dict]:
    """Fresh copies; classification must come from trusted ingest metadata."""
    return [{**s, "classification": "public"} for s in CORPUS_SECTIONS]


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - overlap
    return chunks


def build_chunks(sections: list[dict], chunk_size: int, overlap: int) -> list[dict]:
    records, chunk_id = [], 0
    for doc_id, section in enumerate(sections):
        for local_index, text in enumerate(chunk_text(section["text"], chunk_size, overlap)):
            records.append({
                "chunk_id": str(chunk_id), "doc_id": str(doc_id),
                "section": section["section"], "title": section["title"],
                "chunk_index": local_index,
                "classification": section["classification"], "text": text,
            })
            chunk_id += 1
    return records
