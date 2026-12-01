# Privacy review

Scope: the live UNC Football Assistant. Educational project; not approved for private or regulated data.

## Data inventory and flows
| Data | Where it goes | Stored? |
|---|---|---|
| Football corpus: public goheels.com pages (roster names, positions, class years, heights, weights, hometowns, high schools; schedules, stats, box scores, play-by-play, coaches) | in the repository and the container image; embedded by the model gateway | yes, in the repository: it is public information published by UNC |
| User question (free text) | validated, PII-redacted, then sent to the UNC AI Gateway (embedding, guard, answer) | not persisted by the app; held in memory during the request |
| Model answer | scanned and redacted, returned | in-memory cache only (TTL 1 hour, 512 entries); the cache key is a hash |
| Security audit events and request logs | rule category, PII category, request id, role, outcome, model, tokens, cost, latency, versions | Render logs; no question or answer text |
| Credentials | Render and GitHub secrets | never in git or logs (tested) |

## Controls
- PII is redacted before embedding and generation; retrieved passages and answers are re-redacted; logs hold no user text (tested).
- Role-based access with the filter applied before ranking; the only non-public documents are two fabricated ones, to prove the control.
- A privacy notice on the page says questions go to a model provider.
- Retention: no user content is stored; platform logs expire per Render's settings.

## Risks and gaps
1. **Real people in the data.** Rosters name real student-athletes. All of it is published by UNC; nothing is added or inferred, and requests for addresses, medical or other private details must be declined (tested with the unanswerable questions). A person who objects to being listed should be removed from the data.
2. **Third-party processing.** Questions leave the app for the UNC AI Gateway; its retention terms were not reviewed here.
3. **PII detection is best-effort** (labeled names and common formats). Measured name parity: 33 of 33 after fixes.
4. **No consent flow, no legal review** (FERPA and HIPAA are not engaged because no private or medical data is used; if it ever were, an institutional review would be required first).
5. **Open operations endpoints** unless `OPS_REQUIRE_AUTH=true`: counters only.

## Decision
Acceptable for a public-data classroom project. Not acceptable for any private athlete, student or health data without the items above.
