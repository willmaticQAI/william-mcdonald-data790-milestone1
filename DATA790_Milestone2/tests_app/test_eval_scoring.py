import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))

from dataset import CASES  # noqa: E402
from scoring import (compare_to_baseline, concept_score, is_abstention,  # noqa: E402
                     parse_judge, retrieval_metrics, summarize)


def test_dataset_shape():
    types = {}
    for c in CASES:
        types[c["type"]] = types.get(c["type"], 0) + 1
        assert c["question"] and c["answer_contains"]
        if c["type"] == "unanswerable":
            assert c["expected_sections"] == [] and c["answer_contains"] == ["do not know"]
        else:
            assert c["expected_sections"]
    assert types["paraphrase"] == 20 and types["multi"] == 3 and types["regression"] == 1 and types["unanswerable"] == 10 and types["golden"] == 20
    assert len({c["question"] for c in CASES}) == len(CASES)


def test_concept_and_abstention():
    assert concept_score("Use caching to cut cost", ["cach", "cost"]) == 1.0
    assert concept_score("nothing", ["cach"]) == 0.0
    assert is_abstention("I do not know based on the provided corpus.")
    assert not is_abstention("Chunks preserve context.")
    assert not is_abstention('The assistant should say: "I do not know based on the provided corpus."')
    assert is_abstention('"I do not know based on the provided corpus."')


def test_retrieval_metrics():
    m = retrieval_metrics(["a", "b", "c"], ["b"], 3)
    assert m == {"hit": 1.0, "precision": 1 / 3, "rr": 0.5}
    assert retrieval_metrics(["a"], ["z"], 3)["hit"] == 0.0


def test_parse_judge():
    assert parse_judge("1") == 1.0 and parse_judge("0.5 because") == 0.5
    assert parse_judge("0.7") == 0.0 and parse_judge("") == 0.0 and parse_judge("yes") == 0.0


def _row(**kw):
    base = {"type": "golden", "blocked": False, "hit": 1.0, "precision": 1 / 3, "rr": 1.0, "concept": 1.0,
            "correct": 1.0, "faithful": 1.0, "abstained": False, "latency_ms": 100.0, "cost_usd": 0.0001}
    return {**base, **kw}


def test_summarize_separates_unanswerable_and_blocks():
    rows = [_row(), _row(correct=0.0, abstained=True),
            _row(type="unanswerable", abstained=True), _row(type="unanswerable", abstained=False),
            _row(blocked=True, hit=0.0, correct=0.0)]
    m = summarize(rows)
    assert m["n_answerable"] == 3 and m["n_unanswerable"] == 2
    assert m["abstention_accuracy_unanswerable"] == 0.5
    assert abs(m["false_block_rate"] - 1 / 3) < 1e-3
    assert m["correctness_judge"] == 0.5  # blocked row excluded from quality, counted in block rate


def test_regression_detection():
    base = {"retrieval_hit_rate": 1.0, "correctness_judge": 0.9, "false_block_rate": 0.0}
    assert compare_to_baseline({"retrieval_hit_rate": 1.0, "correctness_judge": 0.88, "false_block_rate": 0.02}, base) == []
    bad = compare_to_baseline({"retrieval_hit_rate": 0.8, "correctness_judge": 0.7, "false_block_rate": 0.2}, base)
    assert len(bad) == 3


def test_human_eval_agreement_math():
    from human_eval import agreement, to_judge_scale
    assert [to_judge_scale(i) for i in (1, 2, 3, 4, 5)] == [0.0, 0.0, 0.5, 1.0, 1.0]
    rows = [{"id": "1", "rater_correct": "5"}, {"id": "2", "rater_correct": "3"}, {"id": "3", "rater_correct": ""}]
    key = {"1": {"llm_correct": 1.0}, "2": {"llm_correct": 1.0}, "3": {"llm_correct": 0.0}}
    r = agreement(rows, key)
    assert r["n_rated"] == 2 and r["exact_agreement"] == 0.5 and r["within_one_level"] == 1.0
