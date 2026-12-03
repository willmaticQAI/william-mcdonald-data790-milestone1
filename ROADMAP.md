# Goal, status and next steps

**Goal.** A cloud-hosted, secured question-answering assistant for UNC football that ingests real football data in three file types, answers with citations under role-based access, defends against prompt injection and personal-data leaks, is evaluated automatically on football questions, and is monitored through a live dashboard. Everything runs in the cloud: Render for the service, GitHub Actions for tests, index build and evaluation.

## Status against the assignment

| Requirement | Status | Evidence | Still needed |
|---|---|---|---|
| Ingestion of 3+ file types | Done | JSON, Markdown, CSV loaders; 132 documents | |
| Multiple chunking strategies, compared | Done | 3 strategies x 3 search modes, `docs/EVALUATION.md` | re-run after the routing fix |
| Hybrid search | Done and measured | best first-result quality with section chunks (MRR 0.884) | |
| Source attribution | Done | every answer lists its passages | |
| Self-RAG with evaluation metrics | Done and measured | no accuracy gain for 2.2x cost, so it stays off | |
| Security (injection, validation, PII, OWASP) | Done, with limits | 103 security tests, LLM guard, OWASP table | independent red team |
| Monitoring and dashboard | Done | `/dashboard`, `/metrics`, JSON logs | |
| Cloud deployment | Live on Render | `render.yaml`, CI | redeploy with the new football build |
| Evaluation framework, automated tests | Done; run 2 complete | 184 tests; main set 1.000, held-out set 0.971 | baseline set (`eval/baseline.json`); gate tested pass and fail |
| Responsible AI (bias, model card, privacy) | Written | `MODEL_CARD.md`, `docs/` | football roster parity measured (all groups 100%); persona audit and human ratings open |
| Cost optimization | Cache and daily cap built | scope-safe cache | measured savings on football |
| Final report | Done (13 pages, `docs/Final_Report.pdf`) | built by `scripts/build_report.js` | proofread |

## Next steps in order

1. **Add the GitHub secret** `UNC_AI_API_KEY` (command in `docs/CLOUD.md`).
2. **Run `Build index`**, then **redeploy** the Render service so the live site serves football.
3. **Run `Evaluation`**; read the results; choose the default chunking and retrieval mode; baseline set (`eval/baseline.json`).
4. **Improve what the evaluation shows** (likely season-leader and aggregation questions).
5. **Write the final report** around the football system and its measured results (done; no slide deck is required).
6. **Human ratings** of a sample of answers, and the persona bias audit on football (roster-lookup parity is done).
