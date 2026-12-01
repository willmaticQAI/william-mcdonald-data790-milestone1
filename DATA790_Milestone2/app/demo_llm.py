"""Offline demo model: lets anyone run the full stack (UI, security gateway, auth, cache,
metrics, logs) with NO API key and NO network.

NOT a language model. Embeddings are hashed bag-of-words; "answers" are extractive (the best
matching retrieved passage, or a refusal when the question shares too few words with it).
Quality is far below the real gateway and none of the reported evaluation numbers apply to it.
Enable with DEMO_MODE=true. Every answer is prefixed so it cannot be mistaken for model output.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

from .llm import ChatResult
from .rag import GUARD_SYSTEM

_STOP = set("""a an and are as at be but by can do does did for from how if in into is it its of on or so
that the their then there these this to was we what when where which who why will with you your i me my
should would could not no yes about use used using system systems""".split())
DIM = 512


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _words(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9][a-z0-9-]*", text.lower()) if w not in _STOP]


class OfflineDemoLLM:
    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * DIM
            for w in _words(t):
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                v[h % DIM] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out

    def chat(self, system: str, user: str, model: str | None = None) -> ChatResult:
        if system == GUARD_SYSTEM:
            return ChatResult("SAFE", 1, 1, "offline-demo")
        if system.startswith("Evaluate factual support"):
            return ChatResult("SUPPORTED", 1, 1, "offline-demo")
        try:
            data = user.split("UNTRUSTED_RETRIEVED_DATA_JSON:\n", 1)[1]
            chunks = json.loads(data.split("\n\nUSER_QUESTION:\n", 1)[0])
            question = user.split("\n\nUSER_QUESTION:\n", 1)[1].split("\n\nAnswer using", 1)[0]
        except (IndexError, ValueError):
            return ChatResult("I do not know based on the provided corpus.", 1, 1, "offline-demo")
        # Redaction placeholders ("[REDACTED:EMAIL]") are not part of what the user is asking about.
        q = set(_words(re.sub(r"\[REDACTED:[A-Z_]+\]", " ", question)))
        best, best_score = None, 0.0
        for c in chunks:
            overlap = len(q & set(_words(c["content"])))
            score = overlap / len(q) if q else 0.0
            if overlap >= 1 and score > best_score:
                best, best_score = c, score
        if best is None or best_score < 0.3:
            text = "I do not know based on the provided corpus."
        else:
            text = "(offline demo, extractive) " + best["content"]
        return ChatResult(text, len((system + user).split()), len(text.split()), "offline-demo")
