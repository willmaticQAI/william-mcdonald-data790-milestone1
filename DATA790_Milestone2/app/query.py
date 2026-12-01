"""Light query understanding: pull season filters out of the question.

"Who led UNC in rushing in 2025?" should only look at 2025 chunks. Chunks with no season (the
coaching staff) always stay eligible. A year that does not exist in the corpus is ignored.
"""
from __future__ import annotations

import re

_YEAR = re.compile(r"\b(20[12]\d)\b")


def seasons_in(question: str, available: set[int]) -> set[int]:
    return {int(y) for y in _YEAR.findall(question) if int(y) in available}


# Soft routing from question wording to the kinds of document that can answer it. Used as a filter
# first; if it leaves too few results the search is repeated without it.
_KIND_HINTS = (
    (re.compile(r"\b(roster|position|hometown|jersey|height|weight|high school|how many players)\b|\bfrom where\b"),
     {"roster"}),
    (re.compile(r"\b(final score|score of|record|wins|losses|beat|defeat|result)\b"), {"schedule", "boxscore", "stats"}),
    (re.compile(r"\b(led|leader|leaders|leading|most)\b"), {"stats"}),
    (re.compile(r"\b(coach|coaches|coordinator)\b"), {"coaches"}),
    (re.compile(r"\bgame against\b|\bbox score\b"), {"boxscore"}),
)


def kinds_in(question: str) -> set[str] | None:
    q = question.lower()
    kinds: set[str] = set()
    for pattern, hint in _KIND_HINTS:
        if pattern.search(q):
            kinds |= hint
    if re.search(r"\b(against|versus|vs)\b", q) and kinds & {"stats", "boxscore"}:
        kinds = (kinds - {"stats"}) | {"boxscore"}       # one specific game: the box score, not season tables
    return kinds or None
