# Evaluation

## The question set
`eval/football_dataset.py` generates **87 questions** deterministically from the data, so answers are computed, not written by a model:

| Category | n | Example |
|---|---:|---|
| roster_count | 5 | How many players are on the 2025 UNC football roster? |
| roster_position | 15 | What position does Alex Taylor play on the 2025 UNC football team? |
| roster_hometown | 10 | Where is Alex Taylor from, on the 2025 UNC football roster? |
| game_score | 12 | What was the final score of UNC's 2025 football game against TCU? |
| season_record | 4 | What was UNC football's win-loss record in 2025? |
| season_leader | 16 | Who led UNC football in rushing yards in 2025? |
| coaches | 3 | Who is UNC football's head coach? |
| box_leader | 8 | Who led UNC in passing yards in the 2025 game against Duke? |
| unanswerable | 10 | other sports and teams, private data, the future, betting, general knowledge |

Each answerable question has `must_contain` (strings a correct answer must include) and `gold` (which chunk holds the answer). A test checks that every gold chunk really exists in the corpus. Season sacks leaders are not asked: the Markdown season tables keep only the top five defenders by tackles.

## Metrics
- **Retrieval** (`python -m eval.retrieval_eval`): hit@1, hit@3, hit@5 and MRR, for 3 chunking strategies x 3 search modes (BM25, vector, hybrid).
- **Answers** (`python -m eval.answer_eval`): an answerable question is correct only if it is answered with every required string (not blocked, not declined); an unanswerable one is correct if declined (a guard block counts). Also false-decline and false-block rates, latency, tokens and cost per query, for three configurations: *baseline*, *deployed* (LLM guard on) and *Self-RAG* (a judge checks the answer is supported and, if not, retrieves again with more context).
- **Regression gate:** `python -m eval.answer_eval --check` fails if accuracy drops more than 0.05 below `eval/baseline.json`.

All of this runs in the `Evaluation` GitHub Actions workflow.

## Results

**Keyword baseline (measured 2026-12-01, no model calls; 77 answerable questions; BM25 with season and document-type filters):**

| Chunking | Chunks | hit@1 | hit@3 | hit@5 | MRR |
|---|---:|---:|---:|---:|---:|
| fixed (600 chars, 100 overlap) | 5,828 | 0.688 | 0.818 | 0.831 | 0.754 |
| record (packed to 600 chars) | 5,893 | 0.636 | 0.844 | 0.844 | 0.738 |
| section (packed to 2,400 chars) | 1,337 | 0.779 | 0.792 | **0.896** | **0.808** |

Keyword search finds every roster, hometown, score, record, coach and box-score question; it is weakest on season leaders (hit@5 0.35 to 0.60 depending on chunking), where the question says "rushing yards" but the table column is `net`. That is the gap vector search should close.

**Pending the first `Evaluation` run (needs the repository secret):** vector and hybrid retrieval, end-to-end answer accuracy for the three configurations, Self-RAG's effect on accuracy, cost and latency, and the default chunking choice. This page will be updated with those numbers; none are claimed yet.

## Limits
- Questions are templated from the data, so they are cleaner than real user questions.
- The gold chunk is defined by the same record formats the loaders produce.
- One run, one corpus; no human ratings yet.
- The retrieval floor `hit@5 >= 0.8` for the keyword baseline is enforced by a test.
