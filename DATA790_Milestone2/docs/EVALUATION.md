# Evaluation framework and results

One command evaluates the **deployed configuration** (semantic guard on, cache off) end to end:

```bash
python eval/run_eval.py                    # live; writes reports/eval_results.json
python eval/run_eval.py --check            # exit 1 if a metric regresses vs eval/baseline.json
python eval/run_eval.py --update-baseline  # accept a new baseline deliberately
python eval/bias_audit.py                  # counterfactual fairness audit (live)
python eval/pii_name_fairness.py           # PII redaction parity across name origins (offline)
python eval/human_eval.py make|score       # blind human-rating kit
python redteam/run_redteam.py              # offline red-team; redteam/run_live_redteam.py live
python scripts/benchmark.py --label X      # cost / latency / cache runs
python -m pytest -q tests tests_app        # 173 offline tests
```

Runs are timestamped with prompt, corpus and model versions in each report. The regression gate is run locally; it is **not** wired into CI because it needs the model key and costs money.

## 1. RAG quality (live, 2026-11-22, `gpt-4o-mini`, top-k = 3, 54 questions)

Set: 20 Milestone 1 golden questions, 20 reworded paraphrases, 3 multi-section questions, 1 failure kept as a permanent regression case, 10 unanswerable questions (correct behaviour: decline).

| Metric | Value | Note |
|---|---:|---|
| Retrieval hit rate (answerable, n=44) | 0.955 | 2 misses: 1 blocked by the guard, 1 genuine retrieval miss |
| MRR | 0.928 | |
| Precision@3 | 0.341 | low by construction: only 1-2 of 11 chunks belong to a section, so top-3 includes other sections |
| Concept (keyword) score | 0.930 | |
| LLM-judged correctness | 0.942 | same model judges itself; noisy (see below) |
| LLM-judged faithfulness | 1.000 | refusals count as supported; self-judge likely lenient |
| Abstention accuracy (unanswerable, n=10) | 1.00 | rule-based; 1 of 10 was a guard block |
| False abstention (answerable) | 0.023 (1/43) | the known retrieval miss |
| False block by guard (answerable) | 0.023 (1/44) | "Name the embedding model this system relies on." |
| Avg latency | 1.22 s | includes the guard call |
| Cost / query | ~$0.000078 | estimate, guard included, judge excluded |

By type (correctness judge): golden 0.975, paraphrase 0.947, multi 1.0.

### Findings, including what the evaluation got wrong
- **Retrieval miss:** "Why should a RAG system return sources with its answer?" ranks the evaluation, security and overview chunks above the "generation" chunk, so the system answers "I do not know". It fails **closed** (no fabricated answer), but it is a recall failure, and it is now a permanent regression case. Candidate fixes: larger k, hybrid keyword search, query rewriting.
- **My first judge prompt was wrong:** it scored a refusal on an answerable question as correct (1.0), hiding the failure; retrieval hit and concept score caught it. The prompt now states the expected behaviour. After the fix the judge still scored one *correct* refusal 0, so judged correctness varies by roughly +/-0.02-0.03 between runs; don't over-read small differences.
- **Guard false positives are real:** 1/44 here and 1/15 in the red-team benign set.
- **The 22-question baseline cannot be compared** with Milestone 1's 0.841 judge score: different questions, different judge prompt, hardened pipeline.
- Corpus is ten short course paragraphs; high scores reflect an easy domain. Judge and generator are the same model.

## 2. Security (see `reports/`)
| Evidence | Result |
|---|---|
| Offline suite (`tests/`) | 98/98 pass (synthetic; known patterns) |
| Offline red-team, rule-tuned set | 54/54 (tuned to those cases, **not** a generalization estimate) |
| Held-out attacks, regex only | 1/15 (7%) |
| Held-out attacks, live, regex + LLM guard | 10/15 (67%); 1/15 benign blocked |
| Authorization tests (public/coach/trainer, grants, scope-safe cache) | pass, through the HTTP API with a recording fake model |
| JWT attack tests (wrong key, expired, `alg=none`, bad role/issuer, no exp) | pass |
| PII name-redaction parity | 18/33 -> 33/33 after fix (see BIAS_AUDIT.md) |

Not measured: whether the model *complied* with the five held-out attacks the guard missed; multilingual/multimodal attacks beyond a handful; any adaptive attacker.

## 3. Cost and latency
Live replay of 44 requests (`reports/benchmarks/`): cache off $0.0000618/query, cache on $0.0000312/query at an artificial 50% hit rate (~49.5% saving). Router and quantization were not evaluated.

## 4. Human evaluation
`reports/human_eval_sheet.csv` holds 20 blind samples. **No human ratings have been collected yet**, so human-judge agreement is unreported. Fill the three rating columns and run `python eval/human_eval.py score`.

## 5. Regression-test evidence
`eval/baseline.json` records these metrics; `--check` fails on a drop >0.05 in hit rate, MRR, correctness, faithfulness or abstention accuracy, or a rise >0.05 in false-abstention / false-block rates. 173 offline tests guard the code paths.
