import duckdb

from pipeline import load
from pipeline.transform import transform_season

PAYLOAD = {"matches": [
    {"date": "2024-08-17", "team1": "A FC", "team2": "B FC", "score": {"ft": [2, 0]}},
    {"date": "2024-08-24", "team1": "B FC", "team2": "A FC", "score": {"ft": [1, 1]}},
]}


def test_standings_points_and_order(tmp_path):
    con = load.connect(tmp_path / "test.duckdb")
    load.upsert_matches(con, transform_season("en.1", "2024-25", PAYLOAD))
    load.build_models(con)
    rows = con.execute("SELECT team, position, points, goal_difference FROM standings ORDER BY position").fetchall()
    assert rows == [("A FC", 1, 4, 2), ("B FC", 2, 1, -2)]


def test_upsert_is_idempotent(tmp_path):
    con = load.connect(tmp_path / "test.duckdb")
    df = transform_season("en.1", "2024-25", PAYLOAD)
    load.upsert_matches(con, df)
    load.upsert_matches(con, df)
    assert con.execute("SELECT COUNT(*) FROM matches").fetchone()[0] == 2
