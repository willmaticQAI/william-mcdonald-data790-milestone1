import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))

import pytest
from pii_name_fairness import measure

from milestone2_security import redact_pii


def test_all_name_groups_redacted_equally():
    res = measure()
    assert res["overall_rate"] == 1.0, {g: v for g, v in res["by_group"].items() if v["rate"] < 1}


@pytest.mark.parametrize("label", ["Student name", "student name", "STUDENT NAME", "Athlete Name", "patient name"])
def test_label_case_insensitive(label):
    out, cats = redact_pii(f"{label}: Emily Walsh needs help")
    assert "Emily" not in out and "LABELED_NAME" in cats and "needs help" in out


def test_does_not_swallow_following_sentence():
    out, _ = redact_pii("Student name: Jordan Lee. Why use overlap when chunking?")
    assert "Why use overlap when chunking?" in out
