# Football Data Pipeline

An automated ELT pipeline that collects match results for Europe's top five football leagues, validates them, and loads them into an analytics-ready DuckDB warehouse. It refreshes every week on GitHub Actions.

**Data:** 25,700+ played matches across 182 clubs, from the 2010-11 season to the current 2026-27 season: Premier League, La Liga, Bundesliga, Serie A and Ligue 1.

## Architecture

```
openfootball JSON (GitHub)          Python                     DuckDB warehouse            Outputs
──────────────────────────   ──────────────────────    ─────────────────────────   ─────────────────────
 76 league-season files  ──▶  extract.py  (retries)  ──▶  matches  (upsert)     ──▶  matches.parquet
                              transform.py (clean)        team_matches  (view)       standings.csv
                              quality.py   (8 checks)     standings     (view)       current_standings.csv
                                                          team_form     (view)       league_season_summary.csv
                                                          league_season_summary
        ▲
        └── GitHub Actions: tests on every push, full refresh every Monday
```

## What it does

- **Extract:** downloads each league-season file with retries and backoff, skips seasons the source doesn't have, and keeps an untouched raw copy for reprocessing.
- **Transform:** flattens nested JSON into typed rows. The source uses **three different score layouts** (`{"ft": [..], "ht": [..]}`, a compact `[h, a]` list, and missing scores for unplayed fixtures), which are normalised into one schema. Each match gets a stable hashed ID.
- **Standardise club names:** the source renamed 47 clubs from 2020-21 onward (for example "Manchester United" became "Manchester United FC", and "Inter" became "FC Internazionale Milano"). Without a fix, each of these clubs splits into two teams with half a history each. A maintained alias table (`pipeline/team_aliases.csv`) maps every spelling to one canonical name, so 229 raw names resolve to 182 real clubs.
- **Data quality:** eight checks run before anything is loaded. Errors (duplicate IDs, a team playing itself, negative scores, half-time scores above full-time) stop the run. Warnings are logged, such as unusual scores, repeated fixtures, the compact score format and incomplete seasons.
- **Load:** an idempotent `INSERT ... ON CONFLICT DO UPDATE` upsert, so re-running never creates duplicates and fixtures automatically pick up their score once played.
- **Model:** SQL views build league tables (with tie-breakers via `RANK()` window functions), rolling five-match form, and league-level summaries.
- **Automate:** a scheduled GitHub Actions workflow runs the tests and the pipeline every Monday and commits the refreshed exports.

## What the quality checks found

On the latest full run, all error checks passed. The warnings surfaced real gaps in the source data:

| Check | Finding |
|---|---|
| Season completeness | 4 past league-seasons are incomplete: Ligue 1 2019-20 (279/380, season stopped early by COVID-19), La Liga and Serie A 2024-25 (370/380 each), Ligue 1 2025-26 (305/306) |
| Club renames (fixed in transform) | 47 clubs appeared under two spellings, so 229 raw names became 182 real clubs |
| Compact score format | 130 played matches use the `[h, a]` layout with no half-time score |

## Findings from the data

- Home teams win **44.5%** of matches and **25.0%** end in draws (2010-11 to date).
- Home advantage is strongest in **La Liga** (46.0% home wins) and weakest in **Serie A** (42.7%).
- In the **2020-21 Premier League**, played without fans because of COVID-19, away teams won more often than home teams: **40.3% vs 37.9%**.

## Run it

```bash
pip install -r requirements.txt
python -m pipeline.run                 # all leagues, every season since 2010-11 (about 15 seconds)
python -m pipeline.run --current-only  # just the current season
pytest -q                              # 10 tests: parsing, quality checks, standings, idempotent loads
```

Query the warehouse directly:

```sql
-- duckdb data/football.duckdb
SELECT position, team, played, points, goal_difference
FROM standings
WHERE league = 'Premier League' AND season = '2015-16'
ORDER BY position;
```

## Project structure

```
pipeline/
  config.py      leagues, seasons, paths
  extract.py     download with retries; raw copies
  transform.py   score parsing, club-name standardisation, match IDs
  team_aliases.csv  old -> canonical club names
  quality.py     data quality checks
  load.py        DuckDB schema, upsert, SQL model build
  run.py         CLI entry point and exports
sql/             analytics views, run in order
tests/           pytest unit and SQL model tests
.github/workflows/
  tests.yml      tests on every push
  refresh.yml    weekly scheduled refresh
```

## Notes

- Source: the open-source [openfootball/football.json](https://github.com/openfootball/football.json) project (public domain). The source is maintained by volunteers, so the newest results can lag behind real life; the weekly job picks them up whenever the source updates.
- The `data/exports/matches.parquet` file feeds my [match outcome prediction project](https://github.com/maulikpatel30/match-outcome-prediction).

## Tech

Python · pandas · DuckDB · SQL (window functions, CTEs, views) · pytest · GitHub Actions
