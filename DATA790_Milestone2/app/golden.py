"""22-question golden set from Milestone 1 (10 manual, 10 AI-assisted+verified, 2 edge cases)."""

GOLDEN_SET = [
    {"question":"What is the main purpose of RAG?","expected_section":"rag_overview","answer_contains":["retriev"]},
    {"question":"What are the main stages in a RAG pipeline?","expected_section":"rag_overview","answer_contains":["chunk","embed"]},
    {"question":"Why preserve document metadata?","expected_section":"ingestion","answer_contains":["metadata"]},
    {"question":"What happens during document ingestion?","expected_section":"ingestion","answer_contains":["extract"]},
    {"question":"What problem can small chunks cause?","expected_section":"chunking","answer_contains":["context"]},
    {"question":"Why use overlap when chunking?","expected_section":"chunking","answer_contains":["bound"]},
    {"question":"What do embeddings represent?","expected_section":"embeddings","answer_contains":["vector"]},
    {"question":"Which embedding model is used?","expected_section":"embeddings","answer_contains":["text-embedding-3-small"]},
    {"question":"Why might someone choose Chroma?","expected_section":"vector_store","answer_contains":["local"]},
    {"question":"What matters when selecting a vector database?","expected_section":"vector_store","answer_contains":["latency","cost"]},
    {"question":"What does top-k mean?","expected_section":"retrieval","answer_contains":["chunk"]},
    {"question":"What happens if k is too large?","expected_section":"retrieval","answer_contains":["irrelevant"]},
    {"question":"Why return sources with an answer?","expected_section":"generation","answer_contains":["source"]},
    {"question":"What if the corpus cannot answer a question?","expected_section":"generation","answer_contains":["do not know"]},
    {"question":"What is a golden evaluation set?","expected_section":"evaluation","answer_contains":["question"]},
    {"question":"How should a RAG failure be analyzed?","expected_section":"evaluation","answer_contains":["retrieval","generation"]},
    {"question":"Why treat retrieved text as data?","expected_section":"security","answer_contains":["instruction"]},
    {"question":"What input should a RAG system validate?","expected_section":"security","answer_contains":["override"]},
    {"question":"How can monthly RAG cost be estimated?","expected_section":"cost","answer_contains":["monthly","query"]},
    {"question":"Name one way to reduce RAG cost.","expected_section":"cost","answer_contains":["cache"]},
    {"question":"Which security controls are not included in this system?","expected_section":"security","answer_contains":["do not know"]},
    {"question":"What is the exact monthly cost for 50,000 queries?","expected_section":"cost","answer_contains":["do not know"]}
]

for _i, _item in enumerate(GOLDEN_SET):
    _item["question_group"] = "manual" if _i < 10 else "ai_assisted_verified" if _i < 20 else "edge_case"
