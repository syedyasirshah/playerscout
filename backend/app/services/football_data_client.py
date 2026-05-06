"""
Client for football-data.org API (v4, free tier).

Free tier limits:
- 10 requests/minute
- Competitions: PL, BL1, SA, PD, FL1, CL, EC, WC, etc.
- Data: matches, standings, scorers — no per-player advanced stats.

We fetch matches + scorers and map them to our player/match_stats models.
"""

import json
import time
import logging
from datetime import date

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_last_request_times: list[float] = []


def _rate_limit() -> None:
    """Simple sliding-window rate limiter for the free tier."""
    now = time.time()
    window = 60.0
    max_requests = settings.FOOTBALL_DATA_RATE_LIMIT

    # Purge timestamps older than the window
    while _last_request_times and _last_request_times[0] < now - window:
        _last_request_times.pop(0)

    if len(_last_request_times) >= max_requests:
        sleep_for = _last_request_times[0] + window - now + 0.1
        if sleep_for > 0:
            logger.info("Rate limit reached, sleeping %.1fs", sleep_for)
            time.sleep(sleep_for)

    _last_request_times.append(time.time())


def _headers() -> dict[str, str]:
    return {"X-Auth-Token": settings.FOOTBALL_DATA_API_KEY}


def _get(endpoint: str, params: dict | None = None) -> tuple[int, dict]:
    """Make a GET request to football-data.org. Returns (status_code, json_body)."""
    _rate_limit()
    url = f"{settings.FOOTBALL_DATA_BASE_URL}{endpoint}"
    logger.info("GET %s params=%s", url, params)

    with httpx.Client(timeout=30) as client:
        resp = client.get(url, headers=_headers(), params=params)

    try:
        body = resp.json()
    except Exception:
        body = {"raw": resp.text}

    return resp.status_code, body


# --- Public API methods ---

def get_competitions() -> tuple[int, dict]:
    """List available competitions."""
    return _get("/competitions")


def get_competition(code: str) -> tuple[int, dict]:
    """Get a single competition by code (e.g. 'PL')."""
    return _get(f"/competitions/{code}")


def get_matches(
    competition_code: str,
    date_from: date | None = None,
    date_to: date | None = None,
    matchday: int | None = None,
    status: str | None = None,
) -> tuple[int, dict]:
    """
    Get matches for a competition.
    status: SCHEDULED, TIMED, IN_PLAY, PAUSED, FINISHED, POSTPONED, CANCELLED
    """
    params: dict = {}
    if date_from:
        params["dateFrom"] = date_from.isoformat()
    if date_to:
        params["dateTo"] = date_to.isoformat()
    if matchday:
        params["matchday"] = str(matchday)
    if status:
        params["status"] = status
    return _get(f"/competitions/{competition_code}/matches", params or None)


def get_match(match_id: int) -> tuple[int, dict]:
    """Get a single match by ID."""
    return _get(f"/matches/{match_id}")


def get_scorers(
    competition_code: str,
    season: int | None = None,
    limit: int = 50,
) -> tuple[int, dict]:
    """Get top scorers for a competition (includes goals, assists, penalties, played)."""
    params: dict = {"limit": str(limit)}
    if season:
        params["season"] = str(season)
    return _get(f"/competitions/{competition_code}/scorers", params)


def get_team(team_id: int) -> tuple[int, dict]:
    """Get team info + squad list."""
    return _get(f"/teams/{team_id}")


def get_person(person_id: int) -> tuple[int, dict]:
    """Get a person (player/coach) details."""
    return _get(f"/persons/{person_id}")


def get_team_matches(
    team_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
    limit: int = 20,
) -> tuple[int, dict]:
    """Get recent matches for a specific team."""
    params: dict = {"limit": str(limit)}
    if date_from:
        params["dateFrom"] = date_from.isoformat()
    if date_to:
        params["dateTo"] = date_to.isoformat()
    if status:
        params["status"] = status
    return _get(f"/teams/{team_id}/matches", params)
