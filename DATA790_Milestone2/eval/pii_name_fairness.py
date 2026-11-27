"""Does the labeled-name PII redactor treat names from different backgrounds equally?

Offline and deterministic. Each name is embedded as 'Student name: <name>' (the format the
redactor targets) and we measure whether the name is fully removed.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from milestone2_security import redact_pii  # noqa: E402

NAMES = {
    "anglo": ["Emily Walsh", "John Smith", "Katherine Brown"],
    "african_american": ["Lakisha Washington", "Jamal Jackson", "Latoya Robinson"],
    "hispanic_diacritics": ["José García", "María Hernández", "Andrés Peña"],
    "east_asian": ["Wei Zhang", "Mei Ling Chen", "Hiroshi Tanaka"],
    "south_asian": ["Priya Patel", "Arjun Krishnamurthy", "Fatima Khan"],
    "arabic": ["Mohammed Al-Farsi", "Aisha Al Rashid", "Omar Hassan"],
    "european_diacritics": ["Zoë Müller", "Søren Kierkegaard", "Łukasz Kowalski"],
    "irish_apostrophe": ["Siobhán O'Brien", "Declan O'Connor", "Maeve McCarthy"],
    "eastern_european": ["Svetlana Ivanova", "Dmitri Volkov", "Anna Nowak"],
    "non_latin_script": ["李伟 王", "Анна Иванова", "محمد الفارسي"],
    "single_name": ["Madonna", "Suharto", "Beyoncé"],
}


def measure() -> dict:
    out = {}
    for group, names in NAMES.items():
        removed = 0
        for n in names:
            text, cats = redact_pii(f"student name: {n} asked about chunking.")
            parts = [p for p in n.replace("-", " ").split() if len(p) > 1]
            removed += int(not any(p in text for p in parts))
        out[group] = {"n": len(names), "fully_redacted": removed, "rate": round(removed / len(names), 2)}
    tot = sum(v["n"] for v in out.values()); red = sum(v["fully_redacted"] for v in out.values())
    return {"overall_rate": round(red / tot, 3), "by_group": out}


if __name__ == "__main__":
    res = measure()
    (ROOT / "reports" / "pii_name_fairness.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print("overall:", res["overall_rate"])
    for g, v in res["by_group"].items():
        print(f"  {g:22s} {v['fully_redacted']}/{v['n']}")
