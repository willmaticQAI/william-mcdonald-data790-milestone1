# Privacy review

Scope: the deployed secure RAG service (educational prototype). **Not** approved for real student, athlete or health records.

## Data inventory and flows
| Data | Where it goes | Stored? |
|---|---|---|
| User question (free text) | validated, normalized, **PII-redacted**, then sent to the UNC AI Gateway (embeddings + chat; plus a guard call) | Not persisted by the app. Held in memory during the request. The cache stores a one-way hash key and the answer, never the question |
| Model answer | scanned and PII-redacted, returned to user | In-memory cache (TTL 1 h, max 512) only |
| Security audit events | stage, action, rule category, PII category, UTC time | Optional JSONL file; no text, names, IDs |
| Request logs / metrics | request id, role, outcome, model, tokens, cost, latency, cache hit, versions | Log Analytics, 30-day retention (Bicep); Prometheus counters hold no identities |
| Credentials | JWT secret, gateway key | Container Apps secrets / local `.env` (git-ignored); never logged (verified by test) |
| Course corpus | Chroma index (in memory or volume) | Public course text only |

## Controls
- **Minimization:** PII is redacted *before* embedding and generation; retrieved chunks and model output are re-redacted; logs contain no user text (tested).
- **Access control:** server-side roles from signed JWTs; unauthorized documents never reach model context (tested end to end); cache is partitioned by authorization scope.
- **Transparency:** UI privacy notice tells users their text goes to a model provider and not to enter sensitive data.
- **Retention/deletion:** the app keeps no user content to delete; operational logs expire after 30 days; removing the resource group deletes everything.

## Risks and gaps
1. **Third-party processing.** Questions leave the app for the UNC AI Gateway (Azure OpenAI). Prompt-retention terms of that service were not reviewed here; confirm them before any non-public use.
2. **PII detection is best-effort.** Regex covers email, US phone, SSN-like, labeled DOB/IDs/names/addresses, Luhn cards, some API keys. Unlabeled names, health data, other national formats are missed. Measured name-redaction parity is in BIAS_AUDIT.md (33/33 after fixes; small sample).
3. **No consent flow or terms of use.** Only a notice. Needed before any real-user pilot.
4. **FERPA/GDPR/HIPAA:** no legal review performed; athlete medical data is explicitly out of scope. The collegiate-athletics use case would require institutional approval, a data-processing agreement, and specialized DLP.
5. **Anonymous public endpoint:** rate limits are per replica; abuse and cost exposure are bounded, not eliminated.
6. **Log content is metadata but still personal-adjacent** (role, timing). Access to Log Analytics should be restricted.
7. **Unverified in cloud:** retention and logging behaviour were designed in IaC but not exercised on Azure.

## Decision
Acceptable for a public-corpus course demonstration. **Not acceptable** for personal or regulated data without the items above.

## Addendum: the live demo
The public Render service (https://secure-rag-demo.onrender.com) runs the keyless offline mode by default, so no question text is sent to any model provider from it. In that configuration `/metrics`, `/dashboard` and `/docs` are open; they expose counters, not question text. If the owner enables the real model there, the privacy notice applies (questions go to the UNC AI Gateway) and the operations endpoints should be protected (`OPS_REQUIRE_AUTH=true`). See `docs/LIVE_DEPLOYMENT.md`.
