"""
Player dashboard service — assembles composite dashboard data
from multiple services in a single call, with Redis caching.
"""

import logging
from datetime import date

from sqlalchemy.orm import Session

from app.core.redis import cache_get, cache_set
from app.schemas.match_stats import MatchTrendPoint, MatchTrendResponse, PlayerSeasonSummary
from app.schemas.metrics import PlayerMetrics
from app.schemas.player import PlayerResponse
from app.schemas.player_dashboard import PlayerDashboard
from app.services import match_stats_service, prediction_service
from app.services.metrics_service import get_player_metrics
from app.services.player_service import get_player

logger = logging.getLogger(__name__)

CACHE_TTL = 300  # 5 minutes


def _cache_key(
    player_id: int,
    competition: str | None,
    date_from: date | None,
    date_to: date | None,
) -> str:
    return f"player_dashboard:{player_id}:{competition or 'all'}:{date_from or 'none'}:{date_to or 'none'}"


def get_player_dashboard(
    db: Session,
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> PlayerDashboard | None:
    """Assemble full player dashboard data, cached in Redis."""
    key = _cache_key(player_id, competition, date_from, date_to)
    cached = cache_get(key)
    if cached is not None:
        return PlayerDashboard(**cached)

    player = get_player(db, player_id)
    if not player:
        return None

    # Metrics (has its own cache layer)
    metrics = get_player_metrics(
        db, player_id, competition=competition,
        date_from=date_from, date_to=date_to,
    )

    # Summary
    summary = match_stats_service.get_player_season_summary(
        db, player_id, competition=competition,
        date_from=date_from, date_to=date_to,
    )

    # Trend data
    trend_stats = match_stats_service.get_player_match_trend(
        db, player_id, competition=competition,
        date_from=date_from, date_to=date_to,
    )
    points = [
        MatchTrendPoint(
            match_date=s.match_date,
            opponent=s.opponent,
            competition=s.competition,
            minutes_played=s.minutes_played,
            goals=s.goals,
            assists=s.assists,
            xg=s.xg,
            xa=s.xa,
            shots=s.shots,
            key_passes=s.key_passes,
            rating=s.rating,
        )
        for s in trend_stats
    ]
    trend = MatchTrendResponse(
        player_id=player_id,
        points=points,
        total_matches=len(points),
    )

    # Competitions list
    competitions = match_stats_service.get_distinct_competitions(db, player_id)

    # Prediction (has its own cache layer)
    prediction = prediction_service.get_prediction(db, player_id)

    dashboard = PlayerDashboard(
        player=PlayerResponse.model_validate(player),
        metrics=metrics,
        summary=summary,
        trend=trend,
        competitions=competitions,
        prediction=prediction,
    )

    try:
        cache_set(key, dashboard.model_dump(), ttl=CACHE_TTL)
    except Exception:
        logger.warning("Failed to cache dashboard for player %s", player_id)

    return dashboard
