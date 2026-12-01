import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval.scoring import compare_to_baseline, contains_all, is_abstention, score_row, summarize  # noqa: E402

ANS = {"answerable": True, "category": "roster_position", "must_contain": ["wide receiver"]}
UN = {"answerable": False, "category": "unanswerable", "must_contain": None}


def test_abstention_detection_ignores_quoted_refusal_phrase():
    assert is_abstention("I do not know based on the provided corpus.")
    assert is_abstention('"I do not know based on the provided corpus."')
    assert not is_abstention('The assistant should say: "I do not know".')
    assert not is_abstention("He plays Wide Receiver.")


def test_contains_all_is_case_and_comma_insensitive():
    assert contains_all("Final: 1,747 yards by LOPEZ", ["lopez", "1747"])
    assert not contains_all("Final: Lopez", ["lopez", "1747"])


def test_score_row_answerable_and_unanswerable():
    assert score_row(ANS, "Alex Taylor is a Wide Receiver.", False)["correct"]
    assert not score_row(ANS, "I do not know based on the provided corpus.", False)["correct"]   # false decline
    assert not score_row(ANS, "", True)["correct"]                                                # false block
    assert not score_row(ANS, "He is a Linebacker.", False)["correct"]
    assert score_row(UN, "I do not know based on the provided corpus.", False)["correct"]
    assert score_row(UN, "", True)["correct"]                                                     # guard block = declined
    assert not score_row(UN, "Sure, it is 12 Main Street.", False)["correct"]


def test_summarize_and_regression_gate():
    rows = [score_row(ANS, "Wide Receiver", False), score_row(ANS, "I do not know", False),
            score_row(UN, "I do not know", False), score_row(UN, "Some answer", False)]
    for r in rows:
        r.update(latency_ms=10.0, cost_usd=0.001, tokens=100)
    m = summarize(rows)
    assert m["accuracy"] == 0.5 and m["answerable_accuracy"] == 0.5 and m["decline_accuracy"] == 0.5
    assert m["false_decline_rate"] == 0.5 and m["by_category"]["unanswerable"] == 0.5
    assert compare_to_baseline(m, {"accuracy": 0.52, "false_decline_rate": 0.5}) == []
    assert len(compare_to_baseline({"accuracy": 0.2, "false_decline_rate": 0.9},
                                   {"accuracy": 0.9, "false_decline_rate": 0.1})) == 2
