"""
Aggregated metrics service — refreshes pre-computed metrics in the
aggregated_metrics table from raw match stats using existing pure functions.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.aggregated_metrics import AggregatedMetrics
from app.models.competition import Competition
from app.models.match import Match
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.services.metrics_service import (
    compute_composite_rating,
    compute_form_index,
    compute_per90,
    compute_position_normalized,
    compute_rolling_averages,
)

logger = logging.getLogger(__name__)


def _get_match_stats(db: Session, player_id: int, competition_id: int | None = None) -> list:
    """Fetch match stats for a player, optionally filtered by competition."""
    query = (
        select(MatchStats)
        .where(
            MatchStats.player_id == player_id,
            MatchStats.opponent != "SEASON_SUMMARY",
        )
        .order_by(MatchStats.match_date.desc())
    )
    if competition_id:
        query = query.join(Match, MatchStats.match_id == Match.id).where(
            Match.competition_id == competition_id
        )
    return list(db.execute(query).scalars().all())


def _upsert_metrics(
    db: Session,
    player_id: int,
    competition_id: int | None,
    period_type: str,
    stats: list,
    position: str,
) -> None:
    """Compute and upsert aggregated metrics for a player/competition/period."""
    if not stats:
        return

    # Limit stats for period-based windows
    if period_type == "last_5":
        stats = stats[:5]
    elif period_type == "last_10":
        stats = stats[:10]

    per90 = compute_per90(stats)
    rolling = compute_rolling_averages(stats, window=5)
    form = compute_form_index(stats, window=5, decay=0.85)
    pos_norm = compute_position_normalized(per90, position)
    composite = compute_composite_rating(pos_norm, position)

    # Find or create
    existing = db.execute(
        select(AggregatedMetrics).where(
            AggregatedMetrics.player_id == player_id,
            AggregatedMetrics.competition_id == competition_id
            if competition_id
            else AggregatedMetrics.competition_id.is_(None),
            AggregatedMetrics.period_type == period_type,
        )
    ).scalar_one_or_none()

    if not existing:
        existing = AggregatedMetrics(
            player_id=player_id,
            competition_id=competition_id,
            period_type=period_type,
        )
        db.add(existing)

    # Populate per-90 stats
    for stat_name, value in per90.stats.items():
        col_name = f"p90_{stat_name}"
        if hasattr(existing, col_name):
            setattr(existing, col_name, value)
    existing.total_minutes = per90.total_minutes
    existing.matches_used = per90.matches_used

    # Populate rolling averages
    for stat_name, value in rolling.averages.items():
        col_name = f"roll_{stat_name}"
        if hasattr(existing, col_name):
            setattr(existing, col_name, value)

    # Form index
    existing.form_score = form.score
    existing.form_trend = form.trend

    # Composite rating
    existing.composite_overall = composite.overall
    existing.composite_attack = composite.attack_score
    existing.composite_creativity = composite.creativity_score
    existing.composite_defense = composite.defense_score

    existing.computed_at = datetime.now(timezone.utc)
    db.flush()


def refresh_player_metrics(db: Session, player_id: int) -> None:
    """Refresh all aggregated metrics for a single player."""
    player = db.execute(
        select(Player).where(Player.id == player_id)
    ).scalar_one_or_none()
    if not player:
        return

    position = player.position

    # Fetch ALL match stats once (with competition_id from Match join)
    all_stats = _get_match_stats(db, player_id)

    # Overall (all competitions)
    for period_type in ("season", "last_5", "last_10"):
        _upsert_metrics(db, player_id, None, period_type, all_stats, position)

    # Group stats by competition_id in Python (avoids N+1 per-competition queries)
    # Fetch competition_id for each stat via a single joined query
    from collections import defaultdict
    comp_rows = db.execute(
        select(MatchStats.id, Match.competition_id)
        .join(Match, MatchStats.match_id == Match.id)
        .where(
            MatchStats.player_id == player_id,
            MatchStats.opponent != "SEASON_SUMMARY",
        )
    ).all()
    stat_comp_map = {row[0]: row[1] for row in comp_rows}

    stats_by_comp: dict[int, list] = defaultdict(list)
    for stat in all_stats:
        comp_id = stat_comp_map.get(stat.id)
        if comp_id:
            stats_by_comp[comp_id].append(stat)

    for comp_id, comp_stats in stats_by_comp.items():
        # Sort by match_date desc (same ordering as _get_match_stats)
        comp_stats.sort(key=lambda s: s.match_date, reverse=True)
        for period_type in ("season", "last_5", "last_10"):
            _upsert_metrics(db, player_id, comp_id, period_type, comp_stats, position)

    db.flush()


def refresh_all_tracked(db: Session) -> dict:
    """Refresh aggregated metrics for all tracked players."""
    players = db.execute(
        select(Player).where(Player.is_tracked == True)  # noqa: E712
    ).scalars().all()

    refreshed = 0
    for player in players:
        try:
            refresh_player_metrics(db, player.id)
            refreshed += 1
        except Exception:
            logger.exception("Failed to refresh metrics for player %d", player.id)

    db.commit()
    logger.info("Refreshed aggregated metrics for %d players", refreshed)
    return {"players_refreshed": refreshed}
