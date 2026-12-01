# Ethical AI checklist

Conservative: **Met** only with direct evidence; **Partial** where something exists but is limited or unverified.

| Area | Item | Status | Evidence / gap |
|---|---|---|---|
| Fairness | Bias testing | **Partial** | PII name parity measured (33/33 after a fix); persona audit on football not yet run |
| | Equal performance | **Partial** | per-category accuracy in the evaluation; no per-group breakdown yet |
| | Representation | **Partial** | all players and seasons are included as published; data reflect UNC's own site |
| Transparency | Model documentation | **Met** | `MODEL_CARD.md`, architecture, evaluation docs |
| | Decision explanation | **Met** | answers cite their source passages; refusals say why |
| | Limitations disclosure | **Met** | model card and evaluation limits |
| Privacy | Data minimization | **Met (design)** | public data only; PII redacted before the model; no prompt storage |
| | PII protection | **Partial** | best-effort patterns; name parity fixed |
| | Consent | **Partial** | privacy notice only; people listed in the data did not individually consent to this project |
| | Data retention | **Met (design)** | no user content stored; logs hold metadata |
| Safety | Content filtering | **Partial** | rules plus LLM guard; unseen attacks blocked 10 of 15 in an earlier test |
| | Adversarial testing | **Met (limited)** | 98 security tests plus red-team sets; no independent red team |
| | Failure modes | **Partial** | documented in the model card; football failures pending the first evaluation run |
| Accountability | Audit logging | **Met** | privacy-safe audit events and JSON request logs |
| | Human oversight | **Not yet** | no human ratings collected |
| | Incident response | **Partial** | runbook written, never exercised |
| Societal | Environmental impact | **Partial** | tokens and cost per query reported; no energy estimate |
| | Dual use | **Partial** | misuse tested and rate-limited; not exhaustive |
