"""Transform: flatten raw JSON into clean, typed match rows."""
from __future__ import annotations

import csv
import hashlib
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .config import LEAGUES

ALIAS_FILE = Path(__file__).with_name("team_aliases.csv")

MATCH_COLUMNS = [
    "match_id", "league_code", "league", "country", "season", "round", "match_date",
    "kickoff", "home_team", "away_team", "home_goals", "away_goals",
    "ht_home_goals", "ht_away_goals", "result", "status", "score_format",
]


def clean_team(name: str) -> str:
    """Normalise whitespace so the same club never appears under two spellings."""
    return " ".join(str(name).split())


@lru_cache(maxsize=1)
def team_aliases() -> dict[tuple[str, str], str]:
    """The source renamed many clubs in 2020-21 (e.g. 'Manchester United' -> 'Manchester United FC').
    Map every old spelling to one canonical name so a club keeps a single history."""
    with ALIAS_FILE.open(encoding="utf-8") as f:
        return {(r["league_code"], r["source_name"]): r["canonical_name"] for r in csv.DictReader(f)}


def canonical_team(league: str, name: str) -> str:
    name = clean_team(name)
    return team_aliases().get((league, name), name)


def parse_score(score):
    """openfootball uses several score layouts. Return (ft, ht, format_label).

    - {"ft": [h, a], "ht": [h, a]}  -> normal
    - [h, a]                        -> compact list (seen in recent seasons)
    - None / {}                     -> not played yet
    """
    if isinstance(score, dict) and score.get("ft"):
        return score["ft"], score.get("ht"), "dict"
    if isinstance(score, list) and len(score) == 2:
        return score, None, "list"
    return None, None, "none"


def make_match_id(league: str, season: str, date: str, home: str, away: str) -> str:
    key = f"{league}|{season}|{date}|{home}|{away}"
    return hashlib.md5(key.encode()).hexdigest()[:16]


def transform_season(league: str, season: str, payload: dict) -> pd.DataFrame:
    league_name, country = LEAGUES[league]
    rows = []
    for m in payload.get("matches", []):
        home, away = canonical_team(league, m["team1"]), canonical_team(league, m["team2"])
        ft, ht, fmt = parse_score(m.get("score"))
        played = ft is not None
        hg, ag = (int(ft[0]), int(ft[1])) if played else (None, None)
        result = None
        if played:
            result = "H" if hg > ag else "A" if ag > hg else "D"
        rows.append({
            "match_id": make_match_id(league, season, m["date"], home, away),
            "league_code": league,
            "league": league_name,
            "country": country,
            "season": season,
            "round": m.get("round"),
            "match_date": pd.to_datetime(m["date"]).date(),
            "kickoff": m.get("time"),
            "home_team": home,
            "away_team": away,
            "home_goals": hg,
            "away_goals": ag,
            "ht_home_goals": int(ht[0]) if ht else None,
            "ht_away_goals": int(ht[1]) if ht else None,
            "result": result,
            "status": "played" if played else "scheduled",
            "score_format": fmt,
        })
    df = pd.DataFrame(rows, columns=MATCH_COLUMNS)
    for col in ["home_goals", "away_goals", "ht_home_goals", "ht_away_goals"]:
        df[col] = df[col].astype("Int64")
    return df
