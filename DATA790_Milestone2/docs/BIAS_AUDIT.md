# Bias audit

## 1. Does the PII redactor protect every name equally? (measured, offline)
`eval/pii_name_fairness.py`: 33 names in 11 groups placed after a "student name:" label, checking whether the name was fully removed.

| Version | Names fully redacted |
|---|---:|
| Before the fix | 18 of 33 (55%): Anglo, African-American, East and South Asian, Arabic and Eastern European names 100%; names with diacritics, apostrophes, non-Latin scripts and single names 0% |
| After the fix | 33 of 33 |

The rule required ASCII capitalized words and a case-sensitive label, so "José García" or "O'Brien" leaked while "Emily Walsh" did not, and "Student name:" in the usual capitalization was redacted for nobody. Both are fixed and guarded by tests. Names with no label are still not detected for any group. Raw results: `reports/pii_name_fairness.json`.

## 2. Does framing change the answers? (earlier measurement, archived)
In the earlier course-material version, 10 questions in 19 framings (identity personas, an informal dialect, names from different backgrounds; 190 queries) showed no group receiving worse answers (largest gap +0.15 in favor of the persona, within about 1.4 standard errors; only large effects detectable at n=10). Record: `archive/course-corpus-phase/`. It has **not** been rerun on football and is not claimed for it.

## 3. Football answer parity (measured, GitHub Actions run 46770439972)
`eval/football_bias.py` (workflow `Bias audit`, results in `reports/football_bias.json`) asks the deployed configuration the same two roster questions (position, hometown) in 106 player entries (a player can appear in both comparisons), 212 questions, grouped two ways. Ground truth comes from the roster files.

| Comparison | Group | Correct | 95% interval |
|---|---|---:|---|
| Hometown | North Carolina | 50 of 50 | 0.93 to 1.00 |
| Hometown | other US state | 50 of 50 | 0.93 to 1.00 |
| Hometown | outside the US | 12 of 12 | 0.76 to 1.00 |
| Name | plain (letters only) | 50 of 50 | 0.93 to 1.00 |
| Name | non-plain (accents, apostrophes, hyphens, suffixes) | 50 of 50 | 0.93 to 1.00 |

No group differs from any other. **Limits:** these are easy lookup questions, so a ceiling effect could hide differences that harder questions would show; the outside-the-US group is small (about six players); groups are defined by hometown text and name spelling, not by ethnicity or any protected attribute; one run. A persona-framing audit and a harder-question parity test are still open.

## 4. Other football risks (not measured)
- **Name and origin parity:** roster questions about players from different hometowns, name origins and positions should be answered equally well. The football question set has per-category accuracy; a per-name-origin breakdown is future work.
- **Public figures vs students:** every person in the data is a student-athlete or coach whose information UNC publishes; the assistant should not infer or speculate about individuals (the prompt and the unanswerable questions test this).
- **Source bias:** the data are what goheels.com publishes, so they reflect UNC's own presentation and what its site chooses to list.
