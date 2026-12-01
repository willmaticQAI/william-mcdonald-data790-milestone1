# Goal, status and next steps

**Goal.** A cloud-hosted, secured question-answering assistant for UNC football that ingests real football data in three file types, answers with citations under role-based access, defends against prompt injection and personal-data leaks, is evaluated automatically on football questions, and is monitored through a live dashboard. Everything runs in the cloud: Render for the service, GitHub Actions for tests, index build and evaluation.

## Status against the assignment

| Requirement | Status | Evidence | Still needed |
|---|---|---|---|
| Ingestion of 3+ file types | Done | JSON, Markdown, CSV loaders; 132 documents | |
| Multiple chunking strategies, compared | Built; keyword results measured | `docs/EVALUATION.md` | vector and hybrid comparison (Evaluation workflow) |
| Hybrid search | Built and tested | BM25 + vectors + RRF, `app/search.py` | measured results |
| Source attribution | Done | every answer lists its passages | |
| Self-RAG with evaluation metrics | Built; not yet measured | `eval/answer_eval.py` | Evaluation workflow run |
| Security (injection, validation, PII, OWASP) | Done, with limits | 98 security tests, LLM guard, OWASP table | independent red team |
| Monitoring and dashboard | Done | `/dashboard`, `/metrics`, JSON logs | |
| Cloud deployment | Live on Render | `render.yaml`, CI | redeploy with the new football build |
| Evaluation framework, automated tests | Built | 178 tests, 87-question set, regression gate | first full run |
| Responsible AI (bias, model card, privacy) | Written | `MODEL_CARD.md`, `docs/` | persona audit on football, human ratings |
| Cost optimization | Cache and daily cap built | scope-safe cache | measured savings on football |
| Final report and slides | **To rewrite** for football | | after the evaluation results exist |

## Next steps in order

1. **Add the GitHub secret** `UNC_AI_API_KEY` (command in `docs/CLOUD.md`).
2. **Run `Build index`**, then **redeploy** the Render service so the live site serves football.
3. **Run `Evaluation`**; read the results; choose the default chunking and retrieval mode; set the regression baseline.
4. **Improve what the evaluation shows** (likely season-leader and aggregation questions).
5. **Rewrite the report and slides** around the football system and its measured results.
6. **Human ratings** of a sample of answers, and the persona bias audit on football.
