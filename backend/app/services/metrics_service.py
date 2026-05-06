"""
Metrics engine — computes per-90 stats, rolling averages, form index,
and position-normalized scores from raw match data.

All metrics are computed on-the-fly and cached in Redis.
"""

import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.models.aggregated_metrics import AggregatedMetrics
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.schemas.metrics import (
    CompositeRating,
    FormIndex,
    Per90Stats,
    PlayerMetrics,
    PositionNormalized,
    RollingAverages,
)
from app.services.position_baselines import get_baselines, get_position_weights

logger = logging.getLogger(__name__)

# Stats to compute per-90 for (must match MatchStats column names)
PER90_STATS = [
    "goals", "assists", "xg", "xa", "shots", "shots_on_target",
    "key_passes", "crosses", "long_balls", "dribbles_completed",
    "tackles", "interceptions", "clearances", "blocks",
    "aerial_duels_won", "fouls_drawn", "fouls_committed", "passes_completed",
]

# Stats to include in rolling averages
ROLLING_STATS = [
    "goals", "assists", "xg", "xa", "shots", "key_passes",
    "tackles", "interceptions", "pass_accuracy", "rating", "minutes_played",
]


def compute_per90(stats: list[MatchStats]) -> Per90Stats:
    """Compute per-90-minute rates across all matches with minutes > 0."""
    valid = [s for s in stats if s.minutes_played and s.minutes_played > 0]
    if not valid:
        return Per90Stats()

    total_minutes = sum(s.minutes_played for s in valid)
    result: dict[str, float] = {}

    for stat_name in PER90_STATS:
        total = 0.0
        for s in valid:
            val = getattr(s, stat_name, None)
            if val is not None:
                total += val
        result[stat_name] = round((total / total_minutes) * 90, 2) if total_minutes > 0 else 0.0

    return Per90Stats(
        **result,
        total_minutes=total_minutes,
        matches_used=len(valid),
    )


def compute_rolling_averages(stats: list[MatchStats], window: int = 5) -> RollingAverages:
    """Compute simple averages over the most recent N matches."""
    # Stats should already be sorted by match_date desc
    recent = stats[:window]
    if not recent:
        return RollingAverages()

    n = len(recent)
    result: dict[str, float | None] = {}

    for stat_name in ROLLING_STATS:
        values = []
        for s in recent:
            val = getattr(s, stat_name, None)
            if val is not None:
                values.append(float(val))

        if stat_name in ("xg", "xa"):
            # These can be None — only average non-null values
            result[stat_name] = round(sum(values) / len(values), 2) if values else None
        else:
            result[stat_name] = round(sum(values) / n, 2) if values else 0.0

    return RollingAverages(
        **result,
        matches_in_window=n,
    )


def compute_form_index(stats: list[MatchStats], window: int = 5, decay: float = 0.85) -> FormIndex:
    """
    Compute a weighted form index using exponential decay.
    Most recent match gets the highest weight.
    """
    recent = stats[:window]

    # Filter to matches that have a rating > 0
    rated = [s for s in recent if s.rating and s.rating > 0]
    if not rated:
        return FormIndex()

    # Compute weights: decay^0, decay^1, decay^2, ...
    raw_weights = [decay ** i for i in range(len(rated))]
    weight_sum = sum(raw_weights)
    weights = [w / weight_sum for w in raw_weights]

    # Weighted average of ratings
    score = sum(r.rating * w for r, w in zip(rated, weights))

    # Trend: compare first half vs second half of window
    mid = len(rated) // 2
    if mid > 0 and len(rated) > 1:
        recent_half = sum(r.rating for r in rated[:mid]) / mid
        older_half = sum(r.rating for r in rated[mid:]) / (len(rated) - mid)
        diff = recent_half - older_half
        if diff > 0.3:
            trend = "rising"
        elif diff < -0.3:
            trend = "declining"
        else:
            trend = "stable"
    else:
        trend = "stable"

    return FormIndex(
        score=round(score, 2),
        trend=trend,
        matches_used=len(rated),
    )


def compute_position_normalized(per90: Per90Stats, position: str) -> PositionNormalized:
    """Normalize per-90 stats relative to position baselines."""
    baselines = get_baselines(position)
    normalized: dict[str, float] = {}

    for stat_name, baseline_val in baselines.items():
        per90_val = getattr(per90, stat_name, 0.0)
        if baseline_val > 0:
            normalized[stat_name] = round(per90_val / baseline_val, 2)
        else:
            normalized[stat_name] = 0.0

    return PositionNormalized(position=position, stats=normalized)


# Stat groupings for composite rating
ATTACK_STATS = ["goals", "xg", "shots_on_target"]
CREATIVITY_STATS = ["assists", "key_passes", "dribbles_completed"]
DEFENSE_STATS = ["tackles", "interceptions", "clearances", "aerial_duels_won"]


def _category_score(norm_stats: dict[str, float], keys: list[str]) -> float:
    """Average of capped (3.0) normalized values for a category."""
    values = [min(norm_stats.get(k, 0.0), 3.0) for k in keys]
    return sum(values) / len(values) if values else 0.0


def _scale_to_100(raw: float) -> int:
    """Scale a 0–3.0 raw score to 0–100, where 2.0x position avg = 100."""
    return min(100, round((raw / 2.0) * 100))


def compute_composite_rating(pos_normalized: PositionNormalized, position: str) -> CompositeRating:
    """Compute a weighted composite rating from position-normalized stats."""
    stats = pos_normalized.stats
    if not stats:
        return CompositeRating()

    weights = get_position_weights(position)
    attack_raw = _category_score(stats, ATTACK_STATS)
    creativity_raw = _category_score(stats, CREATIVITY_STATS)
    defense_raw = _category_score(stats, DEFENSE_STATS)

    composite_raw = (
        attack_raw * weights["attack"]
        + creativity_raw * weights["creativity"]
        + defense_raw * weights["defense"]
    )

    return CompositeRating(
        overall=_scale_to_100(composite_raw),
        attack_score=_scale_to_100(attack_raw),
        creativity_score=_scale_to_100(creativity_raw),
        defense_score=_scale_to_100(defense_raw),
        attack_weight=weights["attack"],
        creativity_weight=weights["creativity"],
        defense_weight=weights["defense"],
    )


def _cache_key(
    player_id: int,
    competition: str | None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> str:
    return f"metrics:{player_id}:{competition or 'all'}:{date_from or 'none'}:{date_to or 'none'}"


def invalidate_metrics_cache(player_id: int) -> None:
    """Invalidate all cached metrics for a player."""
    cache_delete_pattern(f"metrics:{player_id}:*")


def _read_from_aggregated(
    db: Session, player_id: int, competition_id: int | None, period_type: str = "season",
) -> AggregatedMetrics | None:
    """Try to read pre-computed metrics from aggregated_metrics table."""
    query = select(AggregatedMetrics).where(
        AggregatedMetrics.player_id == player_id,
        AggregatedMetrics.competition_id == competition_id
        if competition_id
        else AggregatedMetrics.competition_id.is_(None),
        AggregatedMetrics.period_type == period_type,
    )
    return db.execute(query).scalar_one_or_none()


def _aggregated_to_metrics(
    agg: AggregatedMetrics, player: Player, competition: str | None,
) -> PlayerMetrics:
    """Convert an AggregatedMetrics row into a PlayerMetrics response."""
    per90_data = {}
    for stat_name in PER90_STATS:
        col = f"p90_{stat_name}"
        per90_data[stat_name] = getattr(agg, col, None) or 0.0
    per90 = Per90Stats(
        **per90_data,
        total_minutes=agg.total_minutes or 0,
        matches_used=agg.matches_used or 0,
    )

    rolling_data = {}
    for stat_name in ROLLING_STATS:
        col = f"roll_{stat_name}"
        rolling_data[stat_name] = getattr(agg, col, None)
    rolling = RollingAverages(**rolling_data)

    form = FormIndex(
        score=agg.form_score or 0.0,
        trend=agg.form_trend or "stable",
    )

    pos_norm = compute_position_normalized(per90, player.position)

    weights = get_position_weights(player.position)
    composite = CompositeRating(
        overall=agg.composite_overall or 0,
        attack_score=agg.composite_attack or 0,
        creativity_score=agg.composite_creativity or 0,
        defense_score=agg.composite_defense or 0,
        attack_weight=weights["attack"],
        creativity_weight=weights["creativity"],
        defense_weight=weights["defense"],
    )

    return PlayerMetrics(
        player_id=player.id,
        player_name=player.name,
        position=player.position,
        competition=competition,
        per90=per90,
        rolling_averages=rolling,
        form_index=form,
        position_normalized=pos_norm,
        composite_rating=composite,
    )


def get_player_metrics(
    db: Session,
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> PlayerMetrics | None:
    """
    Orchestrator: fetch player + match data, compute all metrics,
    cache the result, and return the composite response.

    For standard queries (no date range), tries the aggregated_metrics
    table first, falling back to on-the-fly computation.
    """
    # Check cache
    key = _cache_key(player_id, competition, date_from, date_to)
    cached = cache_get(key)
    if cached:
        return PlayerMetrics(**cached)

    # Fetch player
    player = db.execute(
        select(Player).where(Player.id == player_id)
    ).scalar_one_or_none()
    if not player:
        return None

    # For standard queries (no date filters), try aggregated_metrics table
    if not date_from and not date_to and not competition:
        agg = _read_from_aggregated(db, player_id, competition_id=None)
        if agg:
            result = _aggregated_to_metrics(agg, player, competition)
            try:
                cache_set(key, result.model_dump())
            except Exception:
                logger.warning("Failed to cache metrics for player %s", player_id)
            return result

    # Fetch all match stats (excluding SEASON_SUMMARY), sorted most recent first
    query = (
        select(MatchStats)
        .where(
            MatchStats.player_id == player_id,
            MatchStats.opponent != "SEASON_SUMMARY",
        )
        .order_by(MatchStats.match_date.desc())
    )
    if competition:
        query = query.where(MatchStats.competition.ilike(f"%{competition}%"))
    if date_from:
        query = query.where(MatchStats.match_date >= date_from)
    if date_to:
        query = query.where(MatchStats.match_date <= date_to)

    stats = list(db.execute(query).scalars().all())

    if not stats:
        # Return empty metrics rather than None
        return PlayerMetrics(
            player_id=player.id,
            player_name=player.name,
            position=player.position,
            competition=competition,
            per90=Per90Stats(),
            rolling_averages=RollingAverages(),
            form_index=FormIndex(),
            position_normalized=PositionNormalized(position=player.position),
            composite_rating=CompositeRating(),
        )

    # Compute all metrics
    per90 = compute_per90(stats)
    rolling = compute_rolling_averages(stats, window=5)
    form = compute_form_index(stats, window=5, decay=0.85)
    pos_norm = compute_position_normalized(per90, player.position)
    rating = compute_composite_rating(pos_norm, player.position)

    result = PlayerMetrics(
        player_id=player.id,
        player_name=player.name,
        position=player.position,
        competition=competition,
        per90=per90,
        rolling_averages=rolling,
        form_index=form,
        position_normalized=pos_norm,
        composite_rating=rating,
    )

    # Cache the result
    try:
        cache_set(key, result.model_dump())
    except Exception:
        logger.warning("Failed to cache metrics for player %s", player_id)

    return result
