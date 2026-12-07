"""Data quality checks. Failing 'error' checks stop the pipeline before bad data is loaded."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class CheckResult:
    name: str
    severity: str  # "error" or "warning"
    passed: bool
    detail: str


def run_checks(df: pd.DataFrame) -> list[CheckResult]:
    results = []
    played = df[df["status"] == "played"]

    dup = df["match_id"].duplicated().sum()
    results.append(CheckResult("unique_match_id", "error", dup == 0, f"{dup} duplicate match ids"))

    same = (df["home_team"] == df["away_team"]).sum()
    results.append(CheckResult("home_not_away", "error", same == 0, f"{same} matches where a team plays itself"))

    neg = ((played["home_goals"] < 0) | (played["away_goals"] < 0)).sum()
    results.append(CheckResult("non_negative_goals", "error", neg == 0, f"{neg} negative scores"))

    extreme = ((played["home_goals"] > 12) | (played["away_goals"] > 12)).sum()
    results.append(CheckResult("plausible_goals", "warning", extreme == 0, f"{extreme} scores above 12 goals"))

    ht_bad = (
        played["ht_home_goals"].notna()
        & ((played["ht_home_goals"] > played["home_goals"]) | (played["ht_away_goals"] > played["away_goals"]))
    ).sum()
    results.append(CheckResult("halftime_le_fulltime", "error", ht_bad == 0, f"{ht_bad} half-time scores above full-time"))

    # Each team should play each opponent at most once at home per season.
    pair_dup = df.duplicated(["league_code", "season", "home_team", "away_team"]).sum()
    results.append(CheckResult("one_home_fixture_per_pair", "warning", pair_dup == 0, f"{pair_dup} repeated home fixtures"))

    # Completeness: a full double round-robin has n * (n - 1) matches. Flag past seasons with gaps.
    current = df["season"].max()
    gaps = []
    for (league, season), g in df.groupby(["league_code", "season"]):
        teams = pd.unique(g[["home_team", "away_team"]].values.ravel()).size
        expected, got = teams * (teams - 1), (g["status"] == "played").sum()
        if season != current and got < expected:
            gaps.append(f"{league} {season}: {got}/{expected}")
    results.append(CheckResult(
        "season_completeness", "warning", not gaps,
        f"{len(gaps)} past league-seasons incomplete" + (f" ({', '.join(gaps)})" if gaps else ""),
    ))

    list_fmt = (played["score_format"] == "list").sum()
    results.append(CheckResult(
        "compact_score_format", "warning", list_fmt == 0,
        f"{list_fmt} played matches use the compact [h, a] score format (no half-time score)",
    ))
    return results


def raise_on_errors(results: list[CheckResult]) -> None:
    failed = [r for r in results if r.severity == "error" and not r.passed]
    if failed:
        msg = "; ".join(f"{r.name}: {r.detail}" for r in failed)
        raise ValueError(f"Data quality checks failed: {msg}")
