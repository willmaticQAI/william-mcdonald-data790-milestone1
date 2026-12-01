# Ethical AI checklist (re-scored with evidence)

Replaces the Lab 13 checklist (2026-11-16: 6 passed / 12 failed / 1 N/A, generated before Milestones 2 and Phase 1-5 work). Statuses are conservative: **Met** only with direct evidence; **Partial** where something exists but is limited or unverified.

| Area | Item | Status | Evidence / gap |
|---|---|---|---|
| Fairness | Bias testing | **Met (limited)** | `eval/bias_audit.py`: 190 counterfactual queries, 0/18 groups worse; small n |
| | Equal performance | **Partial** | measured parity, but n=10/group and self-judge; effects <0.15 undetectable |
| | Representation | **Not met** | 10-paragraph technical corpus; no representative user or demographic data |
| Transparency | Model documentation | **Met** | `MODEL_CARD.md` (repo root), EVALUATION.md, README |
| | Decision explanation | **Met** | answers return source chunk ids; refusals state why (blocked category / no context) |
| | Limitations disclosure | **Met** | model card + README caveats; failure analysis in EVALUATION.md |
| Privacy | Data minimization | **Met (design)** | PII redacted pre-model; no prompt storage; logs metadata only (tested) |
| | PII protection | **Partial** | best-effort patterns; name parity fixed (33/33); unlabeled/health PII not covered |
| | Consent | **Partial** | UI privacy notice only; no consent flow or terms |
| | Data retention | **Partial** | designed (30-day logs, no user content stored); unverified on Azure |
| Safety | Content filtering | **Partial** | regex + LLM guard, 67% held-out, 1/15 false positive |
| | Adversarial testing | **Met (limited)** | 98 + 54 + 15 held-out + live runs; no independent red team |
| | Failure modes | **Met** | retrieval miss, guard FP, judge flaws documented; regression case added |
| Accountability | Audit logging | **Met (local)** | privacy-safe audit events + JSON request logs; cloud pipeline unverified |
| | Human oversight | **Partial** | blind human-eval kit built; **no ratings collected** |
| | Incident response | **Partial** | `docs/INCIDENT_RESPONSE.md` written, never exercised |
| Societal | Job displacement | **N/A** | educational prototype |
| | Environmental impact | **Partial** | tokens/cost/latency measured; no energy/carbon estimate |
| | Dual use | **Partial** | misuse (injection, extraction) tested and rate-limited; not exhaustive |

Tally: Met 8 (4 qualified) | Partial 9 | Not met 1 | N/A 1. Biggest remaining levers: collect human ratings, enable and verify the real model on the live deployment, independent red-team, representative evaluation data.
