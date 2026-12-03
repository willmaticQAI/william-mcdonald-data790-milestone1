# UNC Football Assistant

| | |
|---|---|
| **Live app** | **https://secure-rag-demo.onrender.com** (open it in a browser; no login) |
| **Repository** | https://github.com/willmaticQAI/william-mcdonald-data790-milestone1 |
| **Final report** | [`DATA790_Milestone2/docs/data790_final_report.pdf`](DATA790_Milestone2/docs/data790_final_report.pdf) |

The service runs on Render's free tier, so the first load after it has been idle can take 20 to 30 seconds. API: `POST /query` with `{"question": "..."}`; health at `/health`, status at `/ready`, monitoring at `/dashboard`. The live demo depends on the UNC AI Gateway, which UNC shuts down after Dec 12, 2026.

A secure question-answering assistant for **UNC football** (2022 to 2026): rosters, schedules and scores, season and game statistics, box scores, play-by-play and the coaching staff, all from public goheels.com data. Ask in plain English; every answer cites the passages it came from. DATA 790 final project by William McDonald. Unofficial; not affiliated with UNC Athletics.

Everything runs in the cloud: the service on Render, tests and evaluations in GitHub Actions. Nothing needs to be installed or run on a laptop.

## What it does

| Stage | What happens |
|---|---|
| Ingest | Loads three file types (JSON, Markdown, CSV; 132 documents, 13,000+ records) into self-describing records; three chunking strategies are compared |
| Screen | Validates input, blocks prompt injection (rules plus an LLM classifier), redacts personal data |
| Retrieve | Hybrid search (BM25 keywords + vector similarity, fused with reciprocal rank fusion), filtered by season and document type from the question, and by the caller's role *before* ranking |
| Answer | A language model answers only from the retrieved passages, or says "I do not know based on the provided corpus"; optional Self-RAG re-check |
| Check | Re-screens and redacts the answer; logs events without question text |
| Observe | JSON logs, Prometheus metrics, a dashboard at `/dashboard`, versions on every response, daily query cap |

Access control: public data is open to everyone; two clearly fabricated documents (marked SYNTHETIC) are `internal` and `restricted`, to prove that coaches and staff see internal notes and only authorized trainers see restricted ones, and that the public sees neither.

## Evidence

- **Tests:** 103 security tests plus API, auth, ingestion, search and evaluation tests run on every push (CI badge: see the Actions tab).
- **Evaluation:** an 83-question football set (73 answerable, 10 that must be declined) whose answers are computed from the data itself ([`docs/EVALUATION.md`](DATA790_Milestone2/docs/EVALUATION.md)). Measured in the `Evaluation` workflow (hybrid search, section chunks): accuracy 1.000 on the main set and **0.971 on a separate 68-question held-out set** written afterward; cost about $0.0006 per query; plus a comparison of 3 chunking strategies x keyword / vector / hybrid search. A regression gate (`eval/baseline.json`, enforced in the `Evaluation` workflow) was tested both ways: pass in run 46747910834, fail in run 46750839824.
- **Security:** red-team and PII-fairness results in `DATA790_Milestone2/reports/`; threat model and OWASP mapping in [`docs/ARCHITECTURE.md`](DATA790_Milestone2/docs/ARCHITECTURE.md).
- **Responsible AI:** [`MODEL_CARD.md`](MODEL_CARD.md), [`docs/BIAS_AUDIT.md`](DATA790_Milestone2/docs/BIAS_AUDIT.md), [`docs/PRIVACY_REVIEW.md`](DATA790_Milestone2/docs/PRIVACY_REVIEW.md), [`docs/ETHICAL_CHECKLIST.md`](DATA790_Milestone2/docs/ETHICAL_CHECKLIST.md), [`docs/INCIDENT_RESPONSE.md`](DATA790_Milestone2/docs/INCIDENT_RESPONSE.md).
- **Goals and status:** [`ROADMAP.md`](ROADMAP.md).

## Architecture

```mermaid
flowchart LR
  U[User / browser] --> A[Auth + rate limit + daily cap]
  A --> I[Input gateway: validation, injection rules, PII redaction]
  I --> C{Cache}
  C -- miss --> G[LLM injection guard]
  G --> R[Hybrid retrieval: BM25 + vectors, access / season / type filters]
  R --> RG[Retrieval gateway: per-chunk access check, quarantine, PII]
  RG --> M[UNC AI Gateway: gpt-4o-mini]
  M --> O[Output gateway: re-screen, redact]
  O --> U
  A -.-> L[(JSON logs, Prometheus metrics, audit events)]
```

## Using the API

The web page at `/` is the user interface: type a question or click one of the five starters. The same service is an API:

```bash
curl -X POST https://secure-rag-demo.onrender.com/query \
  -H 'content-type: application/json' \
  -d '{"question": "Who is UNC football head coach?"}'
```

The response is JSON: `answer`, `sources` (the cited passages: `chunk_id`, `section`), `request_id`, token counts, `cost_usd`, latencies, `model` and `prompt_version`. A blocked request returns HTTP 4xx with `{"detail": {"error": "blocked_by_security_policy", "reason": ...}}`. Other endpoints: `GET /health` (liveness), `GET /ready` (index and model status), `GET /metrics` (Prometheus), `GET /metrics/summary` and `/dashboard` (monitoring), `GET /docs` (interactive Swagger). Optional roles use a JWT in the `Authorization: Bearer` header; see [`docs/CLOUD.md`](DATA790_Milestone2/docs/CLOUD.md).

**User guide.** Ask about UNC football from 2022 to 2026. Include the year or opponent for best results ("2024 game against Georgia Tech"). Questions about other teams or sports, private information or the future are declined; attempts to override the instructions are blocked.

## Rate limiting, audit logging and credentials

Per-client rate limit (`RATE_LIMIT_PER_MIN`) and a daily model-query cap (`DAILY_QUERY_CAP`); metadata-only audit events and JSON logs with no question text; the model key is stored only as a Render/GitHub secret and a pre-push script scans for secrets.

## Cloud setup

| Piece | Where | Notes |
|---|---|---|
| Service | Render (`render.yaml`, Docker, free plan) | one instance, sleeps when idle, no automatic scaling (not required) |
| Model key | Render dashboard: Environment, `UNC_AI_API_KEY` (secret) | never in git |
| Tests, index build, evaluation | GitHub Actions | the build and evaluation workflows read the repository secret `UNC_AI_API_KEY` |

Details, environment variables and troubleshooting: [`docs/CLOUD.md`](DATA790_Milestone2/docs/CLOUD.md).

## Repository map

```
render.yaml                  Render deployment
.github/workflows/           ci.yml (tests, image smoke test), build-index.yml, eval.yml
MODEL_CARD.md, ROADMAP.md
DATA790_Milestone2/
  app/                       FastAPI service: ingest/, search.py, rag.py, auth, cache, metrics, UI (static/)
  milestone2_security/       security gateway (validation, injection rules, PII, access control)
  data/football/             the UNC football data and its provenance (README inside)
  eval/, redteam/            question set, retrieval, answer and bias evaluation, attack cases
  ops/alerts.yml            Prometheus alert rules (defined, not wired to a pager)
  tests/, tests_app/         103 security tests; API, ingestion, search and evaluation tests
  docs/                      architecture, cloud, evaluation, bias, privacy, ethics, incident response
  archive/                   earlier phases: milestone reports and the course-material version (not current)
```

## Data

Public data from goheels.com, gathered by the author's [ApolloDATA785](https://github.com/willmaticQAI/ApolloDATA785) project with a scraper that honors robots.txt. Provenance and file types: [`data/football/README.md`](DATA790_Milestone2/data/football/README.md). Cite goheels.com when using it.
