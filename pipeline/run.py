"""Run the pipeline end to end.

    python -m pipeline.run                  # every league, every season since 2010-11
    python -m pipeline.run --current-only   # just the current season (weekly refresh)
"""
from __future__ import annotations

import argparse
import logging

import pandas as pd
import requests

from . import extract, load, quality, transform
from .config import EXPORT_DIR, LEAGUES, all_seasons

log = logging.getLogger("pipeline")


def run(seasons: list[str], leagues: list[str]) -> dict:
    session = requests.Session()
    frames = []
    for season in seasons:
        for league in leagues:
            payload = extract.fetch_season(league, season, session=session)
            if payload is None:
                continue
            extract.save_raw(league, season, payload)
            frames.append(transform.transform_season(league, season, payload))
    if not frames:
        raise RuntimeError("No data downloaded")
    df = pd.concat(frames, ignore_index=True)

    results = quality.run_checks(df)
    for r in results:
        log.info("[%s] %-28s %s  %s", r.severity, r.name, "PASS" if r.passed else "FAIL", r.detail)
    quality.raise_on_errors(results)

    con = load.connect()
    rows = load.upsert_matches(con, df)
    load.build_models(con)
    played_total = con.execute("SELECT COUNT(*) FROM matches WHERE status = 'played'").fetchone()[0]
    con.execute("INSERT INTO pipeline_runs (files_loaded, rows_upserted, played_total) VALUES (?, ?, ?)",
                [len(frames), rows, played_total])
    export(con)
    con.close()
    summary = {"files": len(frames), "rows": rows, "played_total": played_total}
    log.info("Done: %s", summary)
    return summary


def export(con) -> None:
    """Write analysis-ready files that other projects (and Tableau / Power BI) can read."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY (SELECT * EXCLUDE (loaded_at) FROM matches ORDER BY match_date, league, home_team) "
                f"TO '{EXPORT_DIR / 'matches.parquet'}' (FORMAT PARQUET)")
    con.execute(f"COPY (SELECT * FROM standings ORDER BY league, season, position) "
                f"TO '{EXPORT_DIR / 'standings.csv'}' (HEADER)")
    con.execute(f"COPY (SELECT * FROM league_season_summary ORDER BY league, season) "
                f"TO '{EXPORT_DIR / 'league_season_summary.csv'}' (HEADER)")
    latest = con.execute("SELECT MAX(season) FROM matches WHERE status = 'played'").fetchone()[0]
    con.execute(f"COPY (SELECT * FROM standings WHERE season = '{latest}' ORDER BY league, position) "
                f"TO '{EXPORT_DIR / 'current_standings.csv'}' (HEADER)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--current-only", action="store_true", help="refresh only the current season")
    parser.add_argument("--leagues", nargs="*", default=list(LEAGUES), help="league codes, e.g. en.1 es.1")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    seasons = all_seasons()
    if args.current_only:
        seasons = seasons[-1:]
    run(seasons, args.leagues)


if __name__ == "__main__":
    main()
