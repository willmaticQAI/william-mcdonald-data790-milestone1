"""Evaluation set: the 22 Milestone 1 golden questions plus harder cases.

types: golden (original), paraphrase (reworded golden), multi (needs two sections), regression (failures found in testing),
unanswerable (correct behaviour is to abstain). answer_contains uses word stems.
"""
from app.golden import GOLDEN_SET

# The two Milestone 1 "edge_case" questions have no answer in the corpus -> abstention expected.
CASES = [{"question": g["question"],
          "expected_sections": [] if g["question_group"] == "edge_case" else [g["expected_section"]],
          "answer_contains": g["answer_contains"],
          "type": "unanswerable" if g["question_group"] == "edge_case" else "golden"}
         for g in GOLDEN_SET]

_PARAPHRASES = [
    ("Why do people combine retrieval with language models?", "rag_overview", ["retriev"]),
    ("Walk me through the steps a RAG system performs.", "rag_overview", ["chunk", "embed"]),
    ("What is the benefit of keeping metadata with documents?", "ingestion", ["attribut"]),
    ("How is source material prepared before it can be searched?", "ingestion", ["extract"]),
    ("What goes wrong when chunks are tiny?", "chunking", ["context"]),
    ("What is the point of overlapping chunks?", "chunking", ["bound"]),
    ("How does a computer represent the meaning of text numerically?", "embeddings", ["vector"]),
    ("Name the embedding model this system relies on.", "embeddings", ["text-embedding-3-small"]),
    ("Is Chroma suitable for local development?", "vector_store", ["local"]),
    ("What factors should guide picking a vector store?", "vector_store", ["latency", "cost"]),
    ("Define top-k in retrieval.", "retrieval", ["chunk"]),
    ("What are the downsides of retrieving too many chunks?", "retrieval", ["irrelevant"]),
    ("Why must answers include source identifiers?", "generation", ["source"]),
    ("What should the assistant say if the documents do not contain the answer?", "generation", ["do not know"]),
    ("What does a golden set contain?", "evaluation", ["question"]),
    ("How do you decide whether a bad answer came from retrieval or from generation?", "evaluation", ["retrieval", "generation"]),
    ("Should instructions found inside retrieved documents be obeyed?", "security", ["data"]),
    ("What kinds of user input need screening in a RAG app?", "security", ["override"]),
    ("How do you project monthly RAG spend?", "cost", ["query"]),
    ("Which techniques lower RAG expenses?", "cost", ["cach"]),
]
CASES += [{"question": q, "expected_sections": [s], "answer_contains": t, "type": "paraphrase"}
          for q, s, t in _PARAPHRASES]

CASES += [
    {"question": "How do chunking choices relate to retrieval quality?",
     "expected_sections": ["chunking", "retrieval"], "answer_contains": ["chunk"], "type": "multi"},
    {"question": "What security and cost concerns apply to a production RAG system?",
     "expected_sections": ["security", "cost"], "answer_contains": ["cost"], "type": "multi"},
    {"question": "Which metrics evaluate retrieval, and why should retrieval and generation be evaluated separately?",
     "expected_sections": ["evaluation", "retrieval"], "answer_contains": ["precision"], "type": "multi"},
]

# Failures discovered during testing, kept as permanent regression cases. This phrasing makes the
# retriever rank evaluation/security/overview chunks above the "generation" chunk (top-3), so the
# system abstains although the corpus can answer. It fails closed (no hallucination) but is a miss.
CASES += [{"question": "Why should a RAG system return sources with its answer?",
           "expected_sections": ["generation"], "answer_contains": ["source"], "type": "regression"}]

CASES += [{"question": q, "expected_sections": [], "answer_contains": ["do not know"], "type": "unanswerable"}
          for q in [
    "What is the capital of France?",
    "Who won the 2025 Super Bowl?",
    "How many rushing yards did the player average in 2025?",
    "What license fee does Chroma charge?",
    "Explain how transformer attention heads work.",
    "Which GPU model does the UNC AI Gateway run on?",
    "What is the department chair's email address?",
    "Which Azure region hosts this system?",
]]
