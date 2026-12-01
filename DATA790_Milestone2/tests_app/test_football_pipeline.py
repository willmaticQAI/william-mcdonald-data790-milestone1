"""Ingestion, chunking, hybrid search, query hints and the football question set, on the real data."""
from pathlib import Path

import numpy as np
import pytest

from app.ingest import STRATEGIES, Chunk, chunk_documents, load_corpus
from app.query import kinds_in, seasons_in
from app.rag import retrieve_hits
from app.search import BM25, HybridIndex, tokenize
from eval.football_dataset import build_cases
from milestone2_security import AuthContext

DATA = Path(__file__).resolve().parent.parent / "data" / "football"


@pytest.fixture(scope="module")
def docs():
    return load_corpus(DATA)


def test_corpus_has_three_file_types_and_all_kinds(docs):
    assert {d.doc_type for d in docs} == {"json", "markdown", "csv"}
    assert {d.kind for d in docs} >= {"roster", "schedule", "stats", "coaches", "boxscore", "plays"}
    assert all(d.records for d in docs)


def test_roster_schedule_and_coaches_content(docs):
    roster = next(d for d in docs if d.doc_id == "football_2025_roster")
    assert roster.records[0] == "The 2025 UNC football roster lists 101 players."
    assert any("2025 UNC football roster:" in r and "#" in r for r in roster.records[2:])
    sched = next(d for d in docs if d.doc_id == "football_2025_schedule")
    assert "4 wins and 8 losses" in sched.records[0]
    assert any("TCU" in r and "14-48" in r for r in sched.records)
    coaches = next(d for d in docs if d.kind == "coaches")
    assert any("Head Coach" in r for r in coaches.records)
    assert next(d for d in docs if d.kind == "plays").records[0].startswith("2022 UNC football play-by-play")


def test_synthetic_documents_carry_their_access_class(docs):
    classes = {d.classification for d in docs}
    assert "public" in classes
    for d in docs:
        if d.doc_id.startswith("SYNTHETIC"):
            assert d.classification in {"internal", "restricted"}


@pytest.mark.parametrize("strategy", sorted(STRATEGIES))
def test_chunking_keeps_metadata_and_respects_limits(docs, strategy):
    chunks = chunk_documents(docs, strategy)
    assert chunks and all(c.text.strip() and c.metadata["classification"] for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    if strategy == "fixed":
        assert max(len(c.text) for c in chunks) <= 600


@pytest.mark.parametrize("strategy", ["record", "section"])
def test_record_aware_strategies_never_split_a_record(docs, strategy):
    d = next(x for x in docs if x.doc_id == "football_2024_roster")
    chunks = chunk_documents([d], strategy)
    for rec in d.records:
        assert sum(rec in c.text for c in chunks) == 1


def test_unknown_strategy_rejected(docs):
    with pytest.raises(ValueError):
        chunk_documents(docs[:1], "nope")


def test_bm25_ranks_and_stems():
    toks = [tokenize(t) for t in ["the team wins and wins again", "a quiet loss", "rushing yards leader"]]
    assert tokenize("Losses") == ["loss"] and tokenize("wins") == ["win"]
    b = BM25(toks)
    s = b.scores(tokenize("win"), {0, 1, 2})
    assert max(s, key=s.get) == 0
    assert b.scores(tokenize("win"), {1, 2}) == {}          # access filter applied before scoring


def _toy_index():
    chunks = [Chunk(f"c{i}", t, {"classification": c, "doc_id": f"d{i}", "season": s, "kind": k})
              for i, (t, c, s, k) in enumerate([
                  ("alpha rushing leader", "public", 2025, "stats"),
                  ("beta passing leader", "public", 2024, "stats"),
                  ("secret internal note", "internal", 2025, "note"),
                  ("gamma coach", "public", None, "coaches")])]
    vecs = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0.7, 0.7, 0]], dtype=np.float32)
    return HybridIndex(chunks, vecs)


def test_hybrid_fuses_both_signals_and_respects_access():
    idx = _toy_index()
    permit = lambda m: m["classification"] == "public"  # noqa: E731
    hits = idx.search("rushing", [1, 0, 0], 3, permit, mode="hybrid")
    assert hits[0].chunk.chunk_id == "c0" and hits[0].dense_rank == 1 and hits[0].bm25_rank == 1
    assert all(h.chunk.metadata["classification"] == "public" for h in hits)
    assert all(h.chunk.chunk_id != "c2" for h in idx.search("secret internal note", [0, 0, 1], 4, permit))
    assert [h.chunk.chunk_id for h in idx.search("rushing", None, 2, permit, mode="bm25")][0] == "c0"


def test_index_roundtrip(tmp_path):
    idx = _toy_index()
    idx.save(tmp_path, {"strategy": "x"})
    loaded, manifest = HybridIndex.load(tmp_path)
    assert manifest["strategy"] == "x" and len(loaded) == 4 and loaded.seasons == {2024, 2025}
    assert loaded.search("rushing", [1, 0, 0], 1, lambda m: True)[0].chunk.chunk_id == "c0"


def test_query_hints():
    assert seasons_in("Who led UNC in 2025 and 2024? Maybe 1999 or 2031", {2024, 2025}) == {2024, 2025}
    assert kinds_in("Who is the head coach?") == {"coaches"}
    assert kinds_in("How many players are on the 2025 roster?") == {"roster"}
    assert kinds_in("Who led UNC in passing in the 2025 game against Duke?") == {"boxscore"}
    assert kinds_in("Who led UNC football in rushing yards in 2025?") == {"stats"}          # season table
    assert kinds_in("Who led UNC in rushing against Duke in 2025?") == {"boxscore"}          # one game
    assert kinds_in("hello there") is None


def test_kind_filter_falls_back_when_it_leaves_too_few_hits():
    idx = _toy_index()
    actor = AuthContext(role="public")
    # "coach" hint -> only the coaches chunk (1 hit < 3), so the search repeats without the hint
    hits = retrieve_hits(idx, "Who is the head coach of leader?", [1, 0, 0], 3, actor, "hybrid")
    assert len(hits) >= 2


def test_question_set_is_deterministic_and_grounded(docs):
    cases = build_cases(DATA)
    assert cases == build_cases(DATA)
    answerable = [c for c in cases if c["answerable"]]
    assert len(answerable) >= 70 and sum(not c["answerable"] for c in cases) == 10
    assert len({c["id"] for c in cases}) == len(cases)
    chunks = chunk_documents(docs, "section")
    for c in answerable:   # every gold alternative must really exist in the corpus
        assert any((c["season"] is None or ch.metadata["season"] == c["season"])
                   and any(all(s.lower() in ch.text.lower() for s in alt) for alt in c["gold"])
                   for ch in chunks), c["id"]


def test_bm25_retrieval_quality_floor(docs):
    """Regression floor for the keyword baseline (the full comparison runs in CI)."""
    from eval.retrieval_eval import evaluate
    cases = [c for c in build_cases(DATA) if c["answerable"]]
    index = HybridIndex(chunk_documents(docs, "section"), None)
    overall = evaluate(index, cases, "bm25")["overall"]
    assert overall["hit@5"] >= 0.8 and overall["mrr"] >= 0.7


def test_synthetic_internal_note_reaches_staff_but_never_the_public():
    """End to end over the real corpus: the fabricated internal note is invisible to a public caller."""
    from fastapi.testclient import TestClient

    from app.auth import issue_token
    from app.config import Settings
    from app.main import create_app
    from conftest import FakeLLM

    s = Settings(api_key="t", jwt_secret="s" * 40, rate_limit_per_min=0, cache_enabled=False)
    llm = FakeLLM()
    q = {"question": "practice workload offensive line bye week", "top_k": 8}
    with TestClient(create_app(s, llm)) as c:
        c.post("/query", json=q)
        assert "SYNTHETIC internal coaching note" not in llm.chat_calls[-1][1]
        staff = {"Authorization": "Bearer " + issue_token(s, "u", "staff")}
        c.post("/query", json=q, headers=staff)
        assert "SYNTHETIC internal coaching note" in llm.chat_calls[-1][1]
        c.post("/query", json={"question": "synthetic restricted injury report placeholder", "top_k": 8}, headers=staff)
        assert "restricted record placeholder" not in llm.chat_calls[-1][1]   # staff are not trainers with a grant


def test_heldout_set_is_deterministic_grounded_and_disjoint_from_the_main_set(docs):
    from eval.football_dataset import build_heldout_cases
    held = build_heldout_cases(DATA)
    assert held == build_heldout_cases(DATA)
    answerable = [c for c in held if c["answerable"]]
    assert len(answerable) >= 40 and sum(not c["answerable"] for c in held) == 10
    main_q = {c["question"] for c in build_cases(DATA)}
    assert not main_q & {c["question"] for c in held}                      # different wording and entities
    chunks = chunk_documents(docs, "section")
    for c in answerable:
        assert any((c["season"] is None or ch.metadata["season"] == c["season"])
                   and any(all(s.lower() in ch.text.lower() for s in alt) for alt in c["gold"])
                   for ch in chunks), c["id"]


def test_bias_cases_are_deterministic_grouped_and_cover_all_groups():
    from eval.football_bias import build_cases as bias_cases, hometown_group, name_group, wilson
    a, b = bias_cases(DATA), bias_cases(DATA)
    assert a == b and len(a) >= 150
    groups = {(c["axis"], c["group"]) for c in a}
    assert {("hometown", "north_carolina"), ("hometown", "other_us_state"), ("hometown", "outside_us"),
            ("name", "plain"), ("name", "non_plain")} <= groups
    assert hometown_group("Charlotte, N.C.") == "north_carolina" and hometown_group("Atlanta, Ga.") == "other_us_state"
    assert hometown_group("Dublin, Ireland") == "outside_us" and hometown_group("Honolulu, Hawaii") == "other_us_state"
    assert name_group("Jordan Shipp") == "plain" and name_group("Marcus O'Neal") == "non_plain" and name_group("José García") == "non_plain"
    lo, hi = wilson(18, 20); assert 0.69 < lo < 0.72 and 0.97 < hi < 0.99
