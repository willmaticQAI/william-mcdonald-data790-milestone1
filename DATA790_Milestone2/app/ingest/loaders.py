"""Loaders for the three file types in data/football: JSON, Markdown and CSV.

Every loader returns `Document`s whose `records` are short, self-describing sentences
("2025 UNC football roster: Jordan Shipp, #1, ...") so a retrieved chunk makes sense on its own.
Data comes from public goheels.com pages (see data/football/README.md).
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .types import Document

_SEASON = re.compile(r"(20\d\d)")
_NA = (None, "", "NaN", "nan")


def _season(name: str) -> int | None:
    m = _SEASON.search(name)
    return int(m.group(1)) if m else None


def _kv(d, skip: tuple[str, ...] = ()) -> str:
    """Flatten a stats value (dict, list of dicts or scalar) into 'key=value, ...' text."""
    if isinstance(d, dict):
        return ", ".join(f"{k}={v}" for k, v in d.items()
                         if k not in skip and not isinstance(v, (dict, list)) and v not in _NA)
    if isinstance(d, list):
        return " | ".join(x for x in (_kv(i) for i in d) if x)
    return "" if d in _NA else str(d)


# ---------------------------------------------------------------- Markdown
def load_markdown(path: Path) -> Document:
    """Header lines `key: value` until a blank line (id, title, source, license, classification),
    then one record per non-empty line."""
    header: dict[str, str] = {}
    body: list[str] = []
    in_header = True
    for line in path.read_text(encoding="utf-8").splitlines():
        if in_header:
            if not line.strip():
                in_header = False
                continue
            key, _, value = line.partition(":")
            header[key.strip().lower()] = value.strip()
        elif line.strip():
            body.append(line.strip())
    doc_id = header.get("id", path.stem)
    kind = "coaches" if "coaches" in doc_id else "stats" if "stats" in doc_id else "note"
    return Document(doc_id=doc_id, doc_type="markdown", kind=kind,
                    heading=header.get("title", doc_id), source=header.get("source", path.name),
                    records=body, season=_season(doc_id),
                    classification=header.get("classification", "public"))


# ---------------------------------------------------------------- JSON
def load_roster_json(path: Path) -> Document:
    season = _season(path.stem)
    players = json.loads(path.read_text(encoding="utf-8"))
    records = [f"The {season} UNC football roster lists {len(players)} players."]
    positions = Counter(p.get("positionLong") or "unknown" for p in players)
    records.append(f"{season} UNC football roster by position: "
                   + ", ".join(f"{pos} {n}" for pos, n in positions.most_common()) + ".")
    for p in players:
        height = (f"{p['heightFeet']}'{p['heightInches']}\"" if p.get("heightFeet") not in _NA else None)
        parts = [f"{season} UNC football roster: {p.get('firstName', '')} {p.get('lastName', '')}".strip(),
                 f"#{p['jerseyNumber']}" if p.get("jerseyNumber") not in _NA else None,
                 p.get("positionLong"), p.get("academicYearLong"), height,
                 f"{p['weight']} lbs" if p.get("weight") not in _NA else None,
                 f"from {p['hometown']}" if p.get("hometown") not in _NA else None,
                 f"high school {p['highSchool']}" if p.get("highSchool") not in _NA else None,
                 f"previous school {p['previousSchool']}" if p.get("previousSchool") not in _NA else None]
        records.append(", ".join(x for x in parts if x) + ".")
    return Document(doc_id=path.stem, doc_type="json", kind="roster", season=season,
                    heading=f"UNC football roster {season}",
                    source=f"https://goheels.com/sports/football/roster/{season}", records=records)


def load_schedule_json(path: Path) -> Document:
    season = _season(path.stem)
    games = json.loads(path.read_text(encoding="utf-8"))
    records: list[str] = []
    wins = sum(g.get("result") == "W" for g in games)
    losses = sum(g.get("result") == "L" for g in games)
    if wins or losses:
        records.append(f"The {season} UNC football schedule results: {wins} wins and {losses} losses "
                       f"in {wins + losses} completed games.")
    for g in games:
        where = "at" if g.get("at_vs") == "at" else "vs"
        line = f"{season} UNC football game on {g.get('date')}: {where} {g.get('opponent')} in {g.get('location')}"
        if g.get("result"):
            line += f". Result: {g['result']} {g.get('team_score')}-{g.get('opponent_score')}"
        if g.get("conference"):
            line += " (conference game)"
        records.append(line + f". Game id {g.get('id')}.")
    return Document(doc_id=path.stem, doc_type="json", kind="schedule", season=season,
                    heading=f"UNC football schedule and results {season}",
                    source=f"https://goheels.com/sports/football/schedule/{season}", records=records)


def load_team_stats_json(path: Path) -> Document:
    """Team totals and game-by-game offensive stats (individual leaders come from the Markdown files)."""
    season = _season(path.stem)
    d = json.loads(path.read_text(encoding="utf-8"))
    records = [f"{season} UNC football team statistics, record {d.get('record')}: "
               + _kv(d.get("team_stats", {})) + "."]
    for g in d.get("game_by_game", {}).get("ourOffensiveStats", []):
        if g.get("isAFooterStat"):
            continue
        records.append(f"{season} UNC football offense in the game on {g.get('date')} vs {g.get('opponent')} "
                       f"(result {g.get('result')} {g.get('score')}): "
                       + _kv(g, skip=("isAFooterStat", "boxscoreUrl", "date", "opponent", "result", "score")) + ".")
    return Document(doc_id=path.stem, doc_type="json", kind="stats", season=season,
                    heading=f"UNC football team and game statistics {season}",
                    source=f"https://goheels.com/sports/football/stats/{season}", records=records)


def load_boxscore_json(path: Path) -> Document:
    season = _season(path.stem)
    b = json.loads(path.read_text(encoding="utf-8"))
    game = b.get("game", {})
    teams = b.get("teams", [])
    unc = next((t for t in teams if "north carolina" in t.get("name", "").lower()), teams[0] if teams else {})
    opp = next((t for t in teams if t is not unc), {})
    where = "at" if game.get("at_vs") == "at" else "vs"
    head = f"{season} UNC football box score, {game.get('date')} {where} {game.get('opponent')}"
    records = [f"{head}: North Carolina {unc.get('score')}, {opp.get('name')} {opp.get('score')}; "
               f"result {game.get('result')}."]
    for t in (unc, opp):
        scores = ", ".join(f"Q{s['period']} {s['score']}" for s in t.get("line_scores", []))
        if scores:
            records.append(f"{head}: {t.get('name')} points by quarter: {scores}.")
        leaders = "; ".join(f"{l['name']} {l['stat']} {l['value']}" for l in t.get("leaders", []))
        if leaders:
            records.append(f"{head}: {t.get('name')} game leaders: {leaders}.")
    totals = unc.get("totals", {})
    flat = {k: v for k, v in totals.items() if not isinstance(v, (dict, list)) and v not in _NA}
    first = totals.get("firstdowns", {}) or {}
    records.append(f"{head}: North Carolina team totals: " + _kv(flat)
                   + (f", first downs {first.get('number')} (rushing {first.get('rushing')}, passing {first.get('passing')})"
                      if first else "") + ".")
    for p in unc.get("players", []):
        stats = "; ".join(f"{cat} " + _kv(vals) for cat, vals in (p.get("stats") or {}).items())
        if stats:
            records.append(f"{head}: North Carolina player {p.get('name')}: {stats}.")
    return Document(doc_id=path.stem, doc_type="json", kind="boxscore", season=season,
                    heading=head, source=f"https://goheels.com/sports/football/stats/{season}",
                    records=records)


# ---------------------------------------------------------------- CSV
def load_plays_csv(path: Path, schedules: dict[str, dict]) -> list[Document]:
    """Play-by-play rows, grouped into one Document per game (joined to the schedule by game id)."""
    by_game: dict[str, list[dict]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_game[row["game_id"]].append(row)
    docs = []
    for gid, rows in by_game.items():
        g = schedules.get(gid, {})
        season = _season(str(g.get("date", rows[0].get("date", ""))))
        where = "at" if g.get("at_vs") == "at" else "vs"
        head = f"{season} UNC football play-by-play, {rows[0].get('date')} {where} {g.get('opponent', 'opponent')}"
        records = []
        for i, r in enumerate(rows, 1):
            down = f"{r['down']}&{r['distance']} " if r.get("down") else ""
            text = (r.get("raw_text") or "").strip()
            if text:
                records.append(f"{head}, play {i}: {down}{text}")
        docs.append(Document(doc_id=f"plays_{gid}", doc_type="csv", kind="plays", season=season,
                             heading=head, source=f"https://goheels.com (box score play-by-play, game {gid})",
                             records=records))
    return docs


# ---------------------------------------------------------------- whole corpus
def load_corpus(data_dir: Path) -> list[Document]:
    """Everything under data/football, one Document per source file (plays: one per game)."""
    d = Path(data_dir)
    docs: list[Document] = []
    # Markdown: individual stat leaders and the coaching staff (the JSON versions are not duplicated)
    for p in sorted((d / "markdown").glob("*.md")):
        if "stats" in p.stem or "coaches" in p.stem:
            docs.append(load_markdown(p))
    for p in sorted((d / "synthetic").glob("*.md")):
        docs.append(load_markdown(p))
    # JSON: rosters, schedules, team stats, box scores
    schedules: dict[str, dict] = {}
    for p in sorted((d / "json").glob("football_*_roster.json")):
        docs.append(load_roster_json(p))
    for p in sorted((d / "json").glob("football_*_schedule.json")):
        docs.append(load_schedule_json(p))
        for g in json.loads(p.read_text(encoding="utf-8")):
            schedules[str(g["id"])] = g
    for p in sorted((d / "json").glob("football_*_stats.json")):
        docs.append(load_team_stats_json(p))
    for p in sorted((d / "boxscores").glob("football_*.json")):
        docs.append(load_boxscore_json(p))
    # CSV: play-by-play
    for p in sorted((d / "csv").glob("*.csv")):
        docs.extend(load_plays_csv(p, schedules))
    return [doc for doc in docs if doc.records]
