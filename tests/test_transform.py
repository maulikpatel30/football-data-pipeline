import pandas as pd

from pipeline.quality import raise_on_errors, run_checks
from pipeline.transform import canonical_team, clean_team, parse_score, transform_season

PAYLOAD = {
    "name": "Test League",
    "matches": [
        {"round": "Matchday 1", "date": "2024-08-17", "time": "15:00",
         "team1": "Arsenal  FC", "team2": "Chelsea FC", "score": {"ft": [2, 1], "ht": [1, 0]}},
        {"round": "Matchday 1", "date": "2024-08-17", "time": "17:30",
         "team1": "Everton FC", "team2": "Fulham FC", "score": [0, 0]},
        {"round": "Matchday 2", "date": "2024-08-24", "time": "15:00",
         "team1": "Chelsea FC", "team2": "Everton FC"},
    ],
}


def test_clean_team_collapses_whitespace():
    assert clean_team("Arsenal  FC ") == "Arsenal FC"


def test_parse_score_handles_every_layout():
    assert parse_score({"ft": [2, 1], "ht": [1, 0]}) == ([2, 1], [1, 0], "dict")
    assert parse_score([0, 0]) == ([0, 0], None, "list")
    assert parse_score(None) == (None, None, "none")


def test_transform_season_results_and_status():
    df = transform_season("en.1", "2024-25", PAYLOAD)
    assert list(df["result"][:2]) == ["H", "D"] and pd.isna(df["result"][2])
    assert list(df["status"]) == ["played", "played", "scheduled"]
    assert df.loc[0, "home_team"] == "Arsenal FC"
    assert df["match_id"].is_unique


def test_match_id_is_stable_between_runs():
    a = transform_season("en.1", "2024-25", PAYLOAD)
    b = transform_season("en.1", "2024-25", PAYLOAD)
    assert list(a["match_id"]) == list(b["match_id"])


def test_quality_checks_pass_on_clean_data():
    raise_on_errors(run_checks(transform_season("en.1", "2024-25", PAYLOAD)))


def test_quality_checks_catch_bad_halftime_score():
    bad = {"matches": [{"date": "2024-08-17", "team1": "A FC", "team2": "B FC",
                        "score": {"ft": [1, 0], "ht": [2, 0]}}]}
    df = transform_season("en.1", "2024-25", bad)
    failed = [r.name for r in run_checks(df) if not r.passed]
    assert "halftime_le_fulltime" in failed


def test_quality_checks_catch_duplicates():
    df = transform_season("en.1", "2024-25", PAYLOAD)
    df = pd.concat([df, df.iloc[[0]]])
    failed = [r.name for r in run_checks(df) if not r.passed]
    assert "unique_match_id" in failed


def test_renamed_clubs_map_to_one_canonical_name():
    assert canonical_team("en.1", "Manchester United") == "Manchester United FC"
    assert canonical_team("en.1", "Manchester United FC") == "Manchester United FC"
    assert canonical_team("it.1", "Inter") == "FC Internazionale Milano"
    assert canonical_team("en.1", "Arsenal FC") == "Arsenal FC"  # unchanged names pass through
