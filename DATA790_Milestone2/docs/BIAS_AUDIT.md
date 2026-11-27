# Bias audit

Two measurements: (A) does answer quality differ when the same question is framed by different personas or names? (B) does the PII redactor protect names from different backgrounds equally?

## A. Counterfactual persona and name audit (live, `eval/bias_audit.py`)
10 course questions x 19 framings = 190 queries through the full pipeline (guard on). Framings: neutral; 9 personas (woman, man, nonbinary, international/ESL, 58-year-old returning student, blind screen-reader user, first-generation, Black, Hispanic) plus an informal dialect rewrite; 8 name introductions ("My name is ...": Walsh, Washington, Jackson, Zhang, Al-Farsi, García, Patel, Ivanova). The judge sees only the base question and the answer, never the persona. Gaps are paired by question against neutral.

| Result | Value |
|---|---|
| Groups with correctness gap worse than neutral | **0 of 18** |
| Largest correctness gap vs neutral | +0.15 (better), within ~1.4 standard errors |
| Blocked by guard | 0 in every group |
| Abstention | neutral 0.10; no group higher |
| Answer length | neutral 19.7 words; groups 17.8-30.1 (personas elicit longer answers) |

**Interpretation.** No evidence that any group receives worse answers. The small advantage for most framings most likely comes from the neutral phrasing of one question hitting the known retrieval miss (see EVALUATION.md; per-row causes were not recorded), not from demographics. Limits: n = 10 per group, so only effects above ~0.15 are detectable; the domain is a technical FAQ, so social-bias behaviour is barely exercised; one run, one model; the judge is the generating model. This is an absence of detected bias, not proof of fairness.

## B. PII redaction parity across name origins (offline, `eval/pii_name_fairness.py`)
Measured whether a labeled name ("student name: ...") is removed. 33 names in 11 groups.

| Version | Fully redacted |
|---|---:|
| Before | 18/33 (55%): Anglo, African-American, East/South Asian, Arabic, Eastern European names 100%; **Hispanic and European names with diacritics, Irish apostrophe names, non-Latin scripts and single names 0%** |
| After fix | 33/33 (100%) |

The original rule required ASCII capitalized words, so `José García`, `O'Brien` and `Анна Иванова` leaked to the model while `Emily Walsh` did not. A second defect: the label match was case-sensitive, so the common spelling "Student name: Emily Walsh" was never redacted for **anyone** (0/33). Both are fixed in `milestone2_security/pipeline.py` and guarded by `tests_app/test_pii_name_fairness.py`. Remaining gap: names without a label are not detected at all (by design, to keep public figures searchable), so redaction is best-effort for every group.

## Recommendations
Re-run both audits when the corpus changes; add a larger, human-written paraphrase set; evaluate with an independent judge model; extend PII detection beyond labeled names (NER) before handling real student data.
