# UNC Football Assistant

**Live: https://secure-rag-demo.onrender.com** (free tier: the first load after idle can take 20 to 30 seconds)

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

- **Tests:** 98 security tests plus API, auth, ingestion, search and evaluation tests run on every push (CI badge: see the Actions tab).
- **Evaluation:** an 83-question football set (73 answerable, 10 that must be declined) whose answers are computed from the data itself ([`docs/EVALUATION.md`](DATA790_Milestone2/docs/EVALUATION.md)). Measured in the `Evaluation` workflow: end-to-end accuracy 0.940 (hybrid search, section chunks), and a comparison of 3 chunking strategies x keyword / vector / hybrid search.
- **Security:** red-team and PII-fairness results in `DATA790_Milestone2/reports/`; threat model and OWASP mapping in [`docs/ARCHITECTURE.md`](DATA790_Milestone2/docs/ARCHITECTURE.md).
- **Responsible AI:** [`MODEL_CARD.md`](MODEL_CARD.md), [`docs/BIAS_AUDIT.md`](DATA790_Milestone2/docs/BIAS_AUDIT.md), [`docs/PRIVACY_REVIEW.md`](DATA790_Milestone2/docs/PRIVACY_REVIEW.md), [`docs/ETHICAL_CHECKLIST.md`](DATA790_Milestone2/docs/ETHICAL_CHECKLIST.md), [`docs/INCIDENT_RESPONSE.md`](DATA790_Milestone2/docs/INCIDENT_RESPONSE.md).
- **Goals and status:** [`ROADMAP.md`](ROADMAP.md).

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
  eval/, redteam/            question set, retrieval and answer evaluation, attack cases
  tests/, tests_app/         98 security tests; API, ingestion, search and evaluation tests
  docs/                      architecture, cloud, evaluation, bias, privacy, ethics, incident response
  archive/                   earlier phases: milestone reports and the course-material version (not current)
```

## Data

Public data from goheels.com, gathered by the author's [ApolloDATA785](https://github.com/willmaticQAI/ApolloDATA785) project with a scraper that honors robots.txt. Provenance and file types: [`data/football/README.md`](DATA790_Milestone2/data/football/README.md). Cite goheels.com when using it.
