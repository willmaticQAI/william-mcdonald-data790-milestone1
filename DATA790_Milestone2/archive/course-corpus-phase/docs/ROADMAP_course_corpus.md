# DATA 790 Secure RAG: capabilities, targets and roadmap

Status as of 2026-12-01. Live demo: https://secure-rag-demo.onrender.com (Render free tier; the first load can take 20 to 30 seconds). Evidence for every "measured" claim is in [`DATA790_Milestone2/reports/`](DATA790_Milestone2/reports/) and the [final report](DATA790_Milestone2/docs/data790_final_report.pdf).

## 1. What it does today

| Area | Capabilities |
|---|---|
| Answering | Retrieval-augmented Q&A over a ten-paragraph course corpus; answers cite source passages and decline when the corpus cannot support one. A real model mode (`gpt-4o-mini` + embeddings) and a keyless offline demo. |
| Security | Input validation, injection rules plus an optional LLM guard, PII redaction on input, retrieved text and output, role-based document access (public, coach, staff, trainer with grants), JWT login, per-client rate limit, daily query cap, security headers. |
| Observability | JSON logs with no user text, Prometheus metrics, dashboard, app / prompt / corpus / model versions on every response, run tracking, alert rules (never run). |
| Cost control | Scope-safe exact-match cache, optional model router (off: larger model cost more for no gain), embedding-quantization experiment. |
| Evaluation | 54-question live evaluation with a regression gate, red-team, bias audit, name-redaction fairness test, blind human-rating kit (unrated). |
| Delivery | Runs locally (`make demo`, `docker compose`), three-replica scale-out demo (`make scale-demo`), live Render service, CI on GitHub, report, slides, model card, privacy review. |
| User interface | One page with a question box, five one-click example questions (answered, answered, personal data redacted, out of scope, attack blocked), plain-English blocked and error messages, source chips, daily-usage meter, and a clear banner when running the offline demo or a fallback. |

## 2. What it should be able to do

| Area | Target |
|---|---|
| Athletics use case | Approved public football data with stable athlete IDs; statistics such as yards per game computed in code, not by the model; player-name disambiguation; access rules proven on realistic data. |
| Identity | Institutional single sign-on; an athlete role with per-athlete access control if athletes become users. |
| Retrieval quality | Hybrid keyword + vector search, query rewriting, re-ranking, a larger corpus, a fix for the known miss ("Why should a RAG system return sources...?"). |
| Security | A trained injection classifier, an independent red team, measurement of whether the model obeys attacks that get through, a checked ingestion path for new documents. |
| Production | Automatic scaling on a platform that supports it, with a load test; shared rate-limit and cache store; persistent vector database; secrets manager; verified alert delivery; evaluation run in CI. |
| Evaluation | Human ratings collected; an independent judge model; a larger, more varied question set. |
| Compliance | Legal review (FERPA/HIPAA for real data), consent flow, enforced retention, data agreement with the model provider. |

## 3. Coverage of the assignment requirements

| Requirement | Status | Evidence | Still needed |
|---|---|---|---|
| Complete system with RAG | **Met** | Integrated service, 173 offline tests, live-evaluated | Real model confirmed on the live site |
| Security hardening (injection, validation, PII) | **Met, with limits** | Layered gateway; unseen attacks blocked 10/15 with the LLM guard (1/15 regex alone) | Independent red team; trained classifier |
| Monitoring and observability (tracking, versioning) | **Met** | Logs, metrics, dashboard, run records, version ids | Alert delivery verified in a real environment |
| Cost optimization (caching, model selection, quantization) | **Met** | Cache saving measured; router and quantization measured | Hit rate on real traffic |
| Compliance documentation (model card, bias audit, privacy review) | **Met** | `MODEL_CARD.md`, `docs/BIAS_AUDIT.md`, `docs/PRIVACY_REVIEW.md`, ethics checklist | Legal review if real data is used |
| Cloud deployment with auto-scaling | **Partly met** | Live on Render (one free instance); local 3-replica scale-out; Azure design validated locally | Autoscaling platform and load test |
| Comprehensive evaluation framework | **Mostly met** | 54-question automated suite, regression gate, bias, red-team | **Human ratings** (sheet is blank) |

## 4. Next steps in order

1. **Put the real model live** and verify it (owner sets the key in Render; steps in [`LIVE_DEPLOYMENT.md`](DATA790_Milestone2/docs/LIVE_DEPLOYMENT.md)). Then update the report and slides from "demo mode" to "real model".
2. **Collect the 20 human ratings** (`DATA790_Milestone2/reports/human_eval_sheet.csv`) and score them.
3. **Show automatic scaling**: deploy to a platform with autoscaling (Cloud Run, or the Azure design) and run a load test, or keep the "partly met" wording.
4. **Lock down operations endpoints** on the public site (`OPS_REQUIRE_AUTH=true` plus `JWT_SECRET`).
5. **Improve retrieval** (hybrid search, larger k) and re-run the evaluation gate.
6. **Load an approved athletics dataset** and re-evaluate on the intended domain.
7. **Independent validation**: external red team, independent judge model.

## 5. Definition of done for the submission

- [ ] Live site answers with the real model, banner shows no demo notice, `/ready` shows `"demo_mode": false`
- [ ] Report, slides, README and model card say the same thing as the live site
- [ ] Human ratings scored and reported
- [ ] CI green on the final commit
- [ ] No secrets in the repository or its history
