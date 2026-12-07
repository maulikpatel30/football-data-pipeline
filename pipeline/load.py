"""Load: idempotent upsert into DuckDB, then (re)build SQL models."""
from __future__ import annotations

import duckdb
import pandas as pd

from .config import DB_PATH, SQL_DIR

DDL = """
CREATE TABLE IF NOT EXISTS matches (
    match_id      VARCHAR PRIMARY KEY,
    league_code   VARCHAR NOT NULL,
    league        VARCHAR NOT NULL,
    country       VARCHAR NOT NULL,
    season        VARCHAR NOT NULL,
    round         VARCHAR,
    match_date    DATE NOT NULL,
    kickoff       VARCHAR,
    home_team     VARCHAR NOT NULL,
    away_team     VARCHAR NOT NULL,
    home_goals    INTEGER,
    away_goals    INTEGER,
    ht_home_goals INTEGER,
    ht_away_goals INTEGER,
    result        VARCHAR,
    status        VARCHAR NOT NULL,
    score_format  VARCHAR,
    loaded_at     TIMESTAMP DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_at        TIMESTAMP DEFAULT current_timestamp,
    files_loaded  INTEGER,
    rows_upserted INTEGER,
    played_total  INTEGER
);
"""


def connect(path=DB_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(DDL)
    return con


def upsert_matches(con, df: pd.DataFrame) -> int:
    """Insert new matches and update existing ones (e.g. a scheduled match that now has a score)."""
    if df.empty:
        return 0
    con.register("incoming", df)
    con.execute("""
        INSERT INTO matches (match_id, league_code, league, country, season, round, match_date, kickoff,
                             home_team, away_team, home_goals, away_goals, ht_home_goals, ht_away_goals,
                             result, status, score_format)
        SELECT match_id, league_code, league, country, season, round, match_date, kickoff,
               home_team, away_team, home_goals, away_goals, ht_home_goals, ht_away_goals,
               result, status, score_format
        FROM incoming
        ON CONFLICT (match_id) DO UPDATE SET
            round = excluded.round, kickoff = excluded.kickoff,
            home_goals = excluded.home_goals, away_goals = excluded.away_goals,
            ht_home_goals = excluded.ht_home_goals, ht_away_goals = excluded.ht_away_goals,
            result = excluded.result, status = excluded.status,
            score_format = excluded.score_format, loaded_at = now()
    """)
    con.unregister("incoming")
    return len(df)


def build_models(con) -> None:
    """Run every .sql file in sql/ in name order to (re)create the analytics views."""
    for path in sorted(SQL_DIR.glob("*.sql")):
        con.execute(path.read_text())
