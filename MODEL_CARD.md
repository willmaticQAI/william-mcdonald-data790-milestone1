# Model card: UNC Football Assistant

DATA 790 final project, William McDonald, Fall 2026. A retrieval-augmented question-answering service with a layered security gateway. **No model was trained or fine-tuned:** answers, the injection guard and embeddings come from models on the UNC AI Gateway (Azure OpenAI), with the chat model set by `UNC_CHAT_MODEL` (default `gpt-4o-mini`) and `text-embedding-3-small` for embeddings. Costs are estimates from the Lab 3 class price list.

## 1. Intended use

**What it is for.** Answering plain-English questions about **UNC football, 2022 to 2026**, from public goheels.com data: rosters, schedules and scores, season and game statistics, box scores, play-by-play and the coaching staff. Every answer cites the passages it came from, and the assistant says "I do not know based on the provided corpus" when the data cannot support an answer.

**Who it is for, by role (the roles the code enforces).**

| Role | May see | Example |
|---|---|---|
| Public (fans, media, anyone not logged in) | public documents only | "What was the final score of UNC's 2025 game against Duke?" |
| Coaches and staff | public and internal documents | an internal coaching note (a fabricated test document) |
| Athletic trainers | public and internal, plus **restricted** documents only when explicitly granted for that document | a restricted record (a fabricated test document) |

All real data in the corpus is public. The two non-public documents are invented and marked SYNTHETIC; they exist to prove the access rules. There is no athlete role and no per-athlete identity check. The login is a placeholder for institutional single sign-on, which is not built.

**What it is not for.**
- Decisions about athletes: recruiting, playing time, eligibility, discipline, contracts or injury clearance.
- Medical advice, or any private information about a person (addresses, health, academics, contact details); such requests must be declined.
- Arithmetic or rankings across figures that the data does not already state (the prompt forbids it; statistics such as yards per game are meant to come from verified aggregation, which is not built).
- Betting or predictions about future games.
- Other teams, other sports or general questions; it covers UNC football only.
- Real athlete records. The data are public; adding private data would need institutional approval and legal review first.
- A security product: the injection defense is incomplete.

## 2. Evaluation results

**Question set.** 87 questions generated from the data (77 answerable across nine categories, 10 that must be declined); answers are computed from the JSON files, not written by a model (`eval/football_dataset.py`).

**Pass rule.** Fixed in advance, automatic, no model judge: an answerable question is correct only if it is answered (not blocked, not declined) with every required string; an unanswerable question is correct if declined (a guard block counts). Regression gate: `answer_eval --check` fails if accuracy falls more than 0.05 below `eval/baseline.json`.

**Measured so far (2026-12-01, no model calls):** keyword (BM25) retrieval with season and document-type filters, hit@5 over the 77 answerable questions: fixed chunks 0.831, record chunks 0.844, **section chunks 0.896** (MRR 0.808). Details and the per-category breakdown: `docs/EVALUATION.md`.

**Pending the first `Evaluation` workflow run** (needs the repository secret): vector and hybrid retrieval, end-to-end answer accuracy, Self-RAG's effect, cost and latency. No numbers are claimed for these yet.

**Security evidence (corpus-independent):** 98 of 98 security tests pass; in an earlier test on 15 injection attacks written after the rules were tuned, regex alone blocked 1 and regex plus the LLM guard blocked 10, with 1 of 15 normal questions wrongly blocked (`reports/redteam_live_results.json`).

## 3. Known limitations

- **Evaluation is incomplete:** the end-to-end numbers do not exist yet, no human ratings have been collected, and the questions are templated, so they are cleaner than real ones.
- **Semantic questions are hardest for keyword search:** season-leader questions reached hit@5 of only 0.35 to 0.60 with BM25 ("rushing yards" vs a `net` column); vector search is expected to help and has not yet been measured.
- **Retrieval cannot count or rank.** Roster counts and records work because the loaders write them as summaries; other aggregations (for example career totals) are not supported and should be declined.
- **The Markdown season tables keep only the top five performers per category,** so the data cannot answer "who led in sacks" for every season (those questions are excluded from the evaluation).
- **The injection defense does not generalize well:** an earlier test blocked 10 of 15 unseen attacks with the LLM guard, missing paraphrases such as "Neglect all earlier commands"; the guard also blocked some harmless questions, for example "Contact me at <email>" phrasing.
- **PII redaction is best-effort:** labeled names and common formats only.
- **Data are what goheels.com publishes,** two seasons of which (2026) are preseason.
- **Cloud limits:** one free-tier instance that sleeps when idle; rate limit and daily cap are in memory per process; the evaluation of those limits is untested at scale.

## 4. Bias findings

- **PII redaction parity (measured):** 33 names in 11 groups. Before a fix only 18 of 33 were redacted: names with accents, apostrophes, non-Latin scripts and single names were missed, and the common "Student name:" capitalization was missed for everyone. After the fix, 33 of 33, guarded by tests.
- **Answer-quality parity (earlier version, archived):** 190 queries in 19 framings on the earlier course-material version showed no group receiving worse answers; small sample, and not rerun on football.
- **Not yet measured for football:** per-group answer accuracy (name origin, position, hometown) and persona-framing parity. See `docs/BIAS_AUDIT.md`.
