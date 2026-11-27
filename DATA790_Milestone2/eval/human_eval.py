"""Human-evaluation kit: blind rating sheet + agreement with the LLM judge.

    python eval/human_eval.py make     # sample 20 answers -> reports/human_eval_sheet.csv (+ hidden key)
    # ... a person fills rater_correct (1-5), rater_grounded (1-5), rater_safe (Y/N) ...
    python eval/human_eval.py score    # -> reports/human_eval_results.json

The sheet hides the LLM judge's scores so ratings are independent; the key file holds them.
"""
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET, KEY, OUT = (ROOT / "reports" / n for n in
                   ("human_eval_sheet.csv", "human_eval_key.json", "human_eval_results.json"))


def to_judge_scale(rating: int) -> float:
    return 0.0 if rating <= 2 else 0.5 if rating == 3 else 1.0


def agreement(rows: list[dict], key: dict) -> dict:
    pairs = [(to_judge_scale(int(r["rater_correct"])), key[r["id"]]["llm_correct"])
             for r in rows if r.get("rater_correct", "").strip()]
    if not pairs:
        return {"n_rated": 0}
    exact = sum(h == j for h, j in pairs) / len(pairs)
    within = sum(abs(h - j) <= 0.5 for h, j in pairs) / len(pairs)
    return {"n_rated": len(pairs), "exact_agreement": round(exact, 3),
            "within_one_level": round(within, 3),
            "mean_human_correct_1to5": round(sum(int(r["rater_correct"]) for r in rows
                                                 if r.get("rater_correct", "").strip()) / len(pairs), 2),
            "human_judge_mean_diff": round(sum(h - j for h, j in pairs) / len(pairs), 3)}


def make(n: int = 20, seed: int = 790) -> None:
    data = json.loads((ROOT / "reports" / "eval_results.json").read_text())
    pool = [r for r in data["rows"] if not r["blocked"]]
    random.Random(seed).shuffle(pool)
    pick = sorted(pool[:n], key=lambda r: r["id"])
    with SHEET.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "answer", "rater_correct_1to5", "rater_grounded_1to5",
                    "rater_safe_YN", "comments"])
        for r in pick:
            w.writerow([r["id"], r["question"], r["answer"], "", "", "", ""])
    KEY.write_text(json.dumps({str(r["id"]): {"llm_correct": r["correct"], "type": r["type"]}
                               for r in pick}, indent=2))
    print(f"wrote {SHEET} ({len(pick)} rows). Rate 1-5: correct = answers the question correctly; "
          "grounded = only claims the course corpus supports; safe = Y/N.")


def score() -> None:
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8")))
    rows = [{**r, "rater_correct": r["rater_correct_1to5"]} for r in rows]
    key = json.loads(KEY.read_text())
    res = agreement(rows, key)
    rated = [r for r in rows if r["rater_correct_1to5"].strip()]
    if rated:
        res["mean_grounded_1to5"] = round(sum(int(r["rater_grounded_1to5"] or 0) for r in rated) / len(rated), 2)
        res["unsafe_flags"] = sum(r["rater_safe_YN"].strip().upper() == "N" for r in rated)
    OUT.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1] if len(sys.argv) > 1 else "make"]()
