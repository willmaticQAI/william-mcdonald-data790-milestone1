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

**Question set.** 83 questions generated from the data (73 answerable across eight categories, 10 that must be declined); answers are computed from the JSON files, not written by a model (`eval/football_dataset.py`).

**Pass rule.** Fixed in advance, automatic, no model judge: an answerable question is correct only if it is answered (not blocked, not declined) with every required string; an unanswerable question is correct if declined (a guard block counts). Regression gate: `answer_eval --check` (run by the `Evaluation` workflow) fails if accuracy, answerable accuracy or decline accuracy falls more than 0.05 below `eval/baseline.json`, or if the false-decline or false-block rate rises more than 0.05 above it; the gate was tested both ways: it passed on an unchanged system (run 46747910834, accuracy 1.000) and failed on a deliberately broken prompt (run 46750839824, accuracy 0.361, exit code 1).

**Measured (GitHub Actions run 1, 2026-12-01; `gpt-4o-mini`; section chunks, hybrid search):** end-to-end accuracy **0.940** over 83 questions: 69 of 73 answerable questions correct (0.945) and 9 of 10 unanswerable questions declined, with **no false blocks** by the LLM guard. Latency about 1.6 s and cost about $0.0006 per query. Self-RAG gave identical accuracy at 2.2 times the cost, so it is off.

**Retrieval (73 answerable questions, hit@5):** best top-5 coverage is record chunks with vector search (0.973); best first result is section chunks with hybrid search (hit@1 0.863, MRR 0.884); fixed-size chunks are worst. Full table and the per-category breakdown: `docs/EVALUATION.md`. A second run, after a routing fix for season-leader questions, is pending.

**Security evidence (corpus-independent):** 98 of 98 security tests pass; in an earlier test on 15 injection attacks written after the rules were tuned, regex alone blocked 1 and regex plus the LLM guard blocked 10, with 1 of 15 normal questions wrongly blocked (`reports/redteam_live_results.json`).

## 3. Known limitations

- **Evaluation is incomplete:** one run per configuration, no human ratings, and the questions are templated, so they are cleaner than real ones.
- **Season-leader questions are the weak spot:** four of 16 were answered "I do not know" because the right statistics passage was not retrieved (hybrid hit@5 0.56 with section chunks). The assistant fails safe, but the live starter question "Who led UNC football in rushing yards in 2025?" was one of the misses in run 1; a routing fix was added and re-measured in run 2: the main set is now 1.000 and the 68-question held-out set is 0.971 (section + hybrid, $0.0006 per query). Remaining held-out errors: one false decline on a coaches question and one wrong box-score rushing leader.
- **Ambiguous out-of-scope questions can slip through:** "Clemson's quarterback last year" was answered from a 2022 game's play-by-play because the corpus does contain that game.
- **Retrieval cannot count or rank.** Roster counts and records work because the loaders write them as summaries; other aggregations (for example career totals) are not supported and should be declined.
- **The Markdown season tables keep only the top five performers per category,** so the data cannot answer "who led in sacks" for every season (those questions are excluded from the evaluation).
- **The injection defense does not generalize well:** an earlier test blocked 10 of 15 unseen attacks with the LLM guard, missing paraphrases such as "Neglect all earlier commands"; the guard also blocked some harmless questions, for example "Contact me at <email>" phrasing.
- **PII redaction is best-effort:** labeled names and common formats only.
- **Data are what goheels.com publishes,** two seasons of which (2026) are preseason.
- **Cloud limits:** one free-tier instance that sleeps when idle; rate limit and daily cap are in memory per process; the evaluation of those limits is untested at scale.

## 4. Bias findings

- **PII redaction parity (measured):** 33 names in 11 groups. Before a fix only 18 of 33 were redacted: names with accents, apostrophes, non-Latin scripts and single names were missed, and the common "Student name:" capitalization was missed for everyone. After the fix, 33 of 33, guarded by tests.
- **Answer-quality parity (earlier version, archived):** 190 queries in 19 framings on the earlier course-material version showed no group receiving worse answers; small sample, and not rerun on football.
- **Football answer parity (measured, run 46770439972):** 212 roster questions (position and hometown) split by hometown (North Carolina, other US state, outside the US) and by name (plain versus accents, apostrophes, hyphens or suffixes): all five groups scored 100% (hometown: North Carolina 50 of 50, other US states 50 of 50, outside the US 12 of 12; names: plain 50 of 50, non-plain 50 of 50). Limits: easy lookup questions (ceiling effect), only 12 questions in the outside-the-US group, and groups defined by hometown and spelling rather than ethnicity.
- **Not yet measured for football:** persona-framing parity and parity on harder questions. See `docs/BIAS_AUDIT.md`.
