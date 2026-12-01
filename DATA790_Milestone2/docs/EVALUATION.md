# Evaluation

## The question set
`eval/football_dataset.py` generates **83 questions** deterministically from the data, so answers are computed, not written by a model:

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

Run 1 of the `Evaluation` workflow (GitHub Actions, commit `db6aed7`, 2026-12-01; model `gpt-4o-mini`, embeddings `text-embedding-3-small`). Raw output: the workflow artifact `evaluation-results` (`retrieval_eval.json`, `answer_eval.json`).

### Retrieval: chunking x search mode (73 answerable questions)

| Chunking | Search | Chunks | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---:|---:|---:|---:|---:|
| fixed | keyword (BM25) | 5,828 | 0.726 | 0.863 | 0.877 | 0.796 |
| fixed | vector | 5,828 | 0.616 | 0.740 | 0.740 | 0.678 |
| fixed | hybrid | 5,828 | 0.658 | 0.767 | 0.781 | 0.715 |
| record | keyword | 5,893 | 0.671 | 0.890 | 0.890 | 0.779 |
| record | vector | 5,893 | 0.753 | 0.945 | **0.973** | 0.844 |
| record | hybrid | 5,893 | 0.795 | 0.932 | 0.932 | 0.861 |
| section | keyword | 1,337 | 0.822 | 0.836 | **0.945** | 0.852 |
| section | vector | 1,337 | 0.795 | 0.836 | 0.836 | 0.813 |
| section | hybrid | 1,337 | **0.863** | 0.904 | 0.904 | **0.884** |

There is no single winner. Hybrid search gives the best first result (hit@1, MRR) with section chunks; vector search gives the best top-5 coverage with record chunks (0.973); keyword search is strongest at top-5 with section chunks (0.945). Fixed-size character windows are clearly worst for vector and hybrid search because they cut records apart. Roster counts and positions, hometowns, game scores, season records, coaches and box-score leaders are found essentially every time (hit@5 1.00 in every combination except fixed); **season-leader questions are the hard category** (hybrid hit@5: fixed 0.00, record 0.69, section 0.56).

### End to end: answer accuracy (83 questions, section chunks, hybrid search)

| Configuration | Accuracy | Answerable (73) | Declined correctly (10) | False declines | Latency | Cost / query |
|---|---:|---:|---:|---:|---:|---:|
| baseline (no LLM guard) | 0.940 | 0.945 | 9 of 10 | 3 (4.1%) | 1.1 s | $0.00060 |
| deployed (LLM guard on) | 0.940 | 0.945 | 9 of 10 | 3 (4.1%) | 1.6 s | $0.00060 |
| Self-RAG | 0.940 | 0.945 | 9 of 10 | 3 (4.1%) | 2.5 s | $0.00130 |

- **The LLM guard cost accuracy nothing** (no football question was wrongly blocked) and added about 0.5 s.
- **Self-RAG gave no measured benefit here:** identical accuracy for 2.2 times the cost and 1.5 times the latency, so it stays off in the deployed configuration.
- **The five misses:** four season-leader questions (tackles in 2022, 2024 and 2025; rushing yards in 2025) were answered "I do not know", a retrieval miss that fails safe, not a wrong answer. One unanswerable question ("How many rushing yards did Clemson's quarterback have last year?") was answered from the 2022 play-by-play of UNC's game against Clemson; the question was ambiguous, so it was replaced in the question set (see below).
- Cost per query is about ten times the earlier course-material version ($0.00006) because five 2,400-character passages are sent to the model each time.

### What was tried and changed after run 1
- **Season-leader routing:** a question like "Who led UNC in rushing in 2025?" now searches only season statistics, not box scores. Run 2 will measure the effect.
- **Splitting camelCase field names into words** ("totalTackles" to "total Tackles") was tried to help keyword search and made it worse (section hit@5 0.945 to 0.918, fixed 0.904 to 0.795), so it was reverted.
- **Question set fix:** the ambiguous Clemson question was replaced with one about a team UNC never played.

### Run 2 (after the routing change and question-set fix, 2026-12-01)
Raw output: `reports/answer_eval_run2_heldout_*.json` (held-out) and the workflow artifacts for the main set.

| Question set | Chunking + search | Accuracy | Cost per query | Tokens |
|---|---|---|---|---|
| Main (83) | section + hybrid | **1.000** | $0.00060 | 3,797 |
| Main (83) | record + hybrid | 0.976 | $0.00020 | 1,294 |
| Held-out (68) | section + hybrid | **0.971** | $0.00060 | 3,807 |
| Held-out (68) | record + hybrid | 0.956 | $0.00020 | 1,342 |

- The routing fix works: the main set rose from 0.940 to 1.000 (section) and the season-leader misses are gone.
- **The held-out set is the honest number.** It has 68 new questions (58 answerable, 10 not) with different wording, players, games and seasons, written after run 1. Section + hybrid scored 0.971 on it, so the main-set 1.000 was partly tuned to its own questions. All 10 unanswerable questions were declined in both configurations and nothing was wrongly blocked.
- **Held-out misses (section):** (1) "Who serves as UNC football's wide receivers coach?" was declined although the right passage (Garrick McGee) is the top keyword hit when searched offline, so this is a generation-side false decline, not retrieval; it recurs in the record configuration. (2) "Who ran for the most yards against Notre Dame in 2022?" was answered "Omarion Hampton, 28 yards"; the box-score game leader is Drake Maye with 36, so this is a wrong answer.
- **Held-out misses (record only):** two "most touchdown passes" questions (2024 answered with the wrong statistic, 2025 declined).
- **Decision:** the deployed default stays section + hybrid. It is 1.5 to 2.5 points more accurate than record + hybrid on both sets for three times the cost per query ($0.0006 is still under a tenth of a cent).

### Pending
Investigate the false decline on the coaches question; human ratings.

**Regression baseline:** `eval/baseline.json` holds the metrics of the main-set run with section chunks, hybrid search and the LLM guard (accuracy 1.000, from workflow run 46680238712). The `Evaluation` workflow now passes `--check`, so a run fails if accuracy, answerable accuracy or decline accuracy drops more than 0.05 below it, or if the false-decline or false-block rate rises more than 0.05 above it. The held-out run (0.971) passes this gate.

**Gate tested both ways (2026-12-01):**
- *Pass:* workflow run 46747910834 (section + hybrid, main set) scored accuracy 1.000 and printed `No regressions vs baseline.`
- *Fail:* run 46750839824 used a temporary branch (since deleted) whose system prompt was deliberately broken to decline every question. It scored accuracy 0.361 (answerable 0.274, false-decline 0.726), printed `accuracy: 0.361 < baseline 1.000 - 0.05` and two more regressions, and the run failed with exit code 1.

## Limits
- Questions are templated from the data, so they are cleaner than real user questions.
- The gold chunk is defined by the same record formats the loaders produce.
- One run per configuration, one corpus, no human ratings yet.
- Scoring is by required strings, so a correct answer worded without them would count as wrong.
- A test enforces a keyword-search floor of hit@5 >= 0.8.
