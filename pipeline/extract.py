"""Extract: download raw season files from the openfootball project."""
from __future__ import annotations

import json
import logging
import time

import requests

from .config import RAW_DIR, SOURCE_URL

log = logging.getLogger(__name__)


def fetch_season(league: str, season: str, retries: int = 3, session=None) -> dict | None:
    """Download one league-season. Returns None if the source has no file for it (404)."""
    url = SOURCE_URL.format(season=season, league=league)
    session = session or requests.Session()
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, timeout=30)
            if resp.status_code == 404:
                log.info("No data for %s %s (404)", league, season)
                return None
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, json.JSONDecodeError) as exc:
            log.warning("Attempt %d/%d failed for %s: %s", attempt, retries, url, exc)
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)
    return None


def save_raw(league: str, season: str, payload: dict) -> None:
    """Keep an untouched copy of every file we load (useful for debugging and reprocessing)."""
    path = RAW_DIR / season / f"{league}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False))
