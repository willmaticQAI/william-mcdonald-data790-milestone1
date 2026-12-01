# Architecture and design decisions

```
 User --HTTPS--> Render web service (FastAPI, Docker, one instance)
                   |
                   |  1 auth + rate limit      JWT roles (public / coach / staff / trainer), per-client limit, daily cap
                   |  2 input gateway          length, Unicode, markup checks; injection rules; PII redaction
                   |  3 cache lookup           key = question + role + grants + prompt/corpus/model versions
                   |  4 LLM guard              semantic injection check (fails closed)
                   |  5 hybrid retrieval       BM25 + vectors, RRF fusion; access + season + document-type filters
                   |  6 retrieval gateway      per-chunk access re-check, poisoned-chunk quarantine, PII redaction
                   |  7 generation             model answers only from the passages, or declines
                   |  8 output gateway         injection re-screen, PII/secret redaction
                   v
             answer + cited passages          logs and metrics record metadata only, never question text
 Model gateway: UNC AI Gateway (Azure OpenAI): chat model and text-embedding-3-small
 GitHub Actions: tests, image smoke test, index build, evaluation
```

## Components

| Part | Where | Notes |
|---|---|---|
| Ingestion | `app/ingest/` | loaders for JSON, Markdown and CSV turn each file into short self-describing records ("2025 UNC football roster: ..."); three chunking strategies (`fixed`, `record`, `section`) |
| Search | `app/search.py`, `app/query.py` | BM25 (with plural stemming) and cosine similarity over embeddings, fused by reciprocal rank fusion; season and document-type hints are read from the question |
| Index artifact | `index/` (built by CI) | chunks, float16 vectors and a manifest; used only if it matches the corpus, strategy and embedder, otherwise the service embeds at startup |
| Service | `app/main.py`, `app/rag.py` | endpoints `/query`, `/health`, `/ready`, `/metrics`, `/metrics/summary`, `/dashboard`, UI at `/` |
| Security gateway | `milestone2_security/` | validation, injection rules, PII redaction, access control, audit events |
| Operations | `app/metrics.py`, `app/logging_config.py`, `app/cache.py`, `app/usage.py` | Prometheus metrics, JSON logs, scope-safe cache, daily cap |

## Design decisions

- **Hybrid search.** Keyword search finds names, opponents and numbers exactly; vector search finds paraphrases ("rushing yards" vs a `net=` column). Fusing ranks avoids tuning score scales.
- **Access control before ranking.** A chunk the caller may not see is never scored, so it cannot influence which permitted chunks come back; the gateway re-checks every chunk anyway.
- **Records, not blobs.** Each record states its season and kind, so a retrieved chunk is understandable on its own. Roster and schedule documents also carry computed summaries (player count, wins and losses) because retrieval cannot count.
- **Query hints as a soft filter.** A year in the question restricts results to that season; words like "coach" or "final score" restrict the document type, and the filter is dropped if it leaves fewer than three results.
- **In-memory index.** At about 1,300 to 5,900 chunks, exact numpy search is fast and simple; a managed vector database would add cost and a moving part without a benefit at this size.
- **Model answers are bounded.** The prompt forbids adding up or ranking figures the context does not state; the system declines rather than guessing.
- **Guard fails closed.** If the classifier errors, the request is refused, not waved through.
- **Per-instance state.** Rate limits and the cache live in the process; fine for one instance, to be moved to a shared store before scaling out.

## OWASP LLM Top 10 (2025): design correspondences, not certification

| Risk | Mitigations | Residual risk |
|---|---|---|
| LLM01 Prompt injection | input rules, LLM guard, quarantine of suspicious chunks, untrusted-data prompt, output re-screen | semantic attacks bypass rules; guard blocked 10 of 15 unseen attacks in an earlier test |
| LLM02 Sensitive information disclosure | PII redaction at three points, privacy-safe logs, role-based retrieval | unlabeled and contextual PII undetected |
| LLM05 Improper output handling | output scan; the page renders text only; CSP and security headers | low |
| LLM07 System prompt leakage | extraction patterns, guard, output filter; no secrets in prompts | medium |
| LLM08 Vector and embedding weaknesses | classification metadata, filter before ranking, deny by default | low: ingestion is author-controlled |
| LLM10 Unbounded consumption | input and body caps, rate limit, daily cap, spend metrics | medium: limits are per instance |
