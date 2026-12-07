"""Pipeline configuration."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
EXPORT_DIR = DATA_DIR / "exports"
DB_PATH = DATA_DIR / "football.duckdb"
SQL_DIR = ROOT / "sql"

SOURCE_URL = "https://raw.githubusercontent.com/openfootball/football.json/master/{season}/{league}.json"

# League code -> (display name, country)
LEAGUES = {
    "en.1": ("Premier League", "England"),
    "es.1": ("La Liga", "Spain"),
    "de.1": ("Bundesliga", "Germany"),
    "it.1": ("Serie A", "Italy"),
    "fr.1": ("Ligue 1", "France"),
}

FIRST_SEASON_START = 2010


def season_label(start_year: int) -> str:
    """2024 -> '2024-25'."""
    return f"{start_year}-{str(start_year + 1)[-2:]}"


def current_season_start(today=None) -> int:
    """European seasons start in July/August."""
    import datetime as dt

    today = today or dt.date.today()
    return today.year if today.month >= 7 else today.year - 1


def all_seasons(today=None) -> list[str]:
    return [season_label(y) for y in range(FIRST_SEASON_START, current_season_start(today) + 1)]
