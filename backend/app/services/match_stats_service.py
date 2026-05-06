import logging
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.redis import cache_delete, cache_delete_pattern, cache_get, cache_set
from app.models.competition import Competition
from app.models.match import Match
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.models.team import Team
from app.schemas.match_stats import MatchStatsCreate, MatchStatsUpdate, PlayerSeasonSummary
from app.services.metrics_service import invalidate_metrics_cache

logger = logging.getLogger(__name__)


def invalidate_player_data_caches(player_id: int) -> None:
    """Invalidate all player-specific data caches (summary, trend, competitions, etc.)."""
    cache_delete_pattern(f"summary:{player_id}:*")
    cache_delete_pattern(f"trend:{player_id}:*")
    cache_delete(f"competitions:{player_id}")
    cache_delete(f"opponents:{player_id}")
    cache_delete_pattern(f"player_dashboard:{player_id}:*")
    cache_delete("dashboard:stats")


def _exclude_season_summary(query):
    """Exclude SEASON_SUMMARY rows — prefer match_id check, fallback to string."""
    return query.filter(MatchStats.opponent != "SEASON_SUMMARY")


def get_player_match_stats(
    db: Session,
    player_id: int,
    page: int = 1,
    size: int = 20,
    competition: str | None = None,
    opponent: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    venue: str | None = None,
) -> tuple[list[MatchStats], int]:
    query = db.query(MatchStats).filter(
        MatchStats.player_id == player_id,
    )
    query = _exclude_season_summary(query)

    if competition:
        query = query.outerjoin(Match, MatchStats.match_id == Match.id).outerjoin(
            Competition, Match.competition_id == Competition.id
        ).filter(
            (Competition.name.ilike(f"%{competition}%"))
            | (MatchStats.competition.ilike(f"%{competition}%"))
        )
    if opponent:
        query = query.filter(MatchStats.opponent.ilike(f"%{opponent}%"))
    if date_from:
        query = query.filter(MatchStats.match_date >= date_from)
    if date_to:
        query = query.filter(MatchStats.match_date <= date_to)
    if venue:
        query = query.filter(MatchStats.venue == venue)

    total = query.count()
    items = (
        query.order_by(MatchStats.match_date.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return items, total


def get_match_stat(db: Session, stat_id: int) -> MatchStats | None:
    return db.query(MatchStats).filter(MatchStats.id == stat_id).first()


def create_match_stat(db: Session, data: MatchStatsCreate) -> MatchStats:
    stat = MatchStats(**data.model_dump())
    db.add(stat)
    db.commit()
    db.refresh(stat)
    invalidate_metrics_cache(stat.player_id)
    invalidate_player_data_caches(stat.player_id)
    return stat


def bulk_create_match_stats(db: Session, items: list[MatchStatsCreate]) -> int:
    # Pre-fetch existing (player_id, match_date, opponent) tuples in one query
    # to avoid N+1 duplicate checks
    player_ids_in_batch = {d.player_id for d in items}
    existing_rows = (
        db.query(MatchStats.player_id, MatchStats.match_date, MatchStats.opponent)
        .filter(
            MatchStats.player_id.in_(player_ids_in_batch),
            MatchStats.opponent != "SEASON_SUMMARY",
        )
        .all()
    )
    existing_set = {(r[0], r[1], r[2]) for r in existing_rows}

    created = 0
    for data in items:
        if data.opponent == "SEASON_SUMMARY":
            continue
        if (data.player_id, data.match_date, data.opponent) in existing_set:
            continue

        stat = MatchStats(**data.model_dump())
        db.add(stat)
        existing_set.add((data.player_id, data.match_date, data.opponent))
        created += 1

    db.commit()
    # Invalidate cache for all affected players
    for pid in player_ids_in_batch:
        invalidate_metrics_cache(pid)
        invalidate_player_data_caches(pid)
    return created


def update_match_stat(db: Session, stat_id: int, data: MatchStatsUpdate) -> MatchStats | None:
    stat = get_match_stat(db, stat_id)
    if not stat:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(stat, field, value)

    db.commit()
    db.refresh(stat)
    invalidate_metrics_cache(stat.player_id)
    invalidate_player_data_caches(stat.player_id)
    return stat


def delete_match_stat(db: Session, stat_id: int) -> bool:
    stat = get_match_stat(db, stat_id)
    if not stat:
        return False
    player_id = stat.player_id
    db.delete(stat)
    db.commit()
    invalidate_metrics_cache(player_id)
    invalidate_player_data_caches(player_id)
    return True


def _summary_cache_key(
    player_id: int, competition: str | None, date_from: date | None, date_to: date | None,
) -> str:
    return f"summary:{player_id}:{competition or 'all'}:{date_from or 'none'}:{date_to or 'none'}"


def get_player_season_summary(
    db: Session,
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> PlayerSeasonSummary | None:
    key = _summary_cache_key(player_id, competition, date_from, date_to)
    cached = cache_get(key)
    if cached:
        return PlayerSeasonSummary(**cached)

    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        return None

    query = db.query(MatchStats).filter(
        MatchStats.player_id == player_id,
        MatchStats.opponent != "SEASON_SUMMARY",
    )
    if competition:
        query = query.filter(MatchStats.competition.ilike(f"%{competition}%"))
    if date_from:
        query = query.filter(MatchStats.match_date >= date_from)
    if date_to:
        query = query.filter(MatchStats.match_date <= date_to)

    stats = query.all()
    if not stats:
        return PlayerSeasonSummary(
            player_id=player_id,
            player_name=player.name,
            competition=competition,
            matches_played=0,
            total_minutes=0,
            total_goals=0,
            total_assists=0,
            avg_xg=None,
            avg_xa=None,
            avg_rating=0.0,
            total_yellow_cards=0,
            total_red_cards=0,
            avg_pass_accuracy=0.0,
            total_tackles=0,
            total_interceptions=0,
        )

    xg_values = [s.xg for s in stats if s.xg is not None]
    xa_values = [s.xa for s in stats if s.xa is not None]
    pa_values = [s.pass_accuracy for s in stats if s.pass_accuracy > 0]
    rating_values = [s.rating for s in stats if s.rating > 0]

    result = PlayerSeasonSummary(
        player_id=player_id,
        player_name=player.name,
        competition=competition,
        matches_played=len(stats),
        total_minutes=sum(s.minutes_played for s in stats),
        total_goals=sum(s.goals for s in stats),
        total_assists=sum(s.assists for s in stats),
        avg_xg=round(sum(xg_values) / len(xg_values), 2) if xg_values else None,
        avg_xa=round(sum(xa_values) / len(xa_values), 2) if xa_values else None,
        avg_rating=round(sum(rating_values) / len(rating_values), 2) if rating_values else 0.0,
        total_yellow_cards=sum(s.yellow_cards for s in stats),
        total_red_cards=sum(s.red_cards for s in stats),
        avg_pass_accuracy=round(sum(pa_values) / len(pa_values), 1) if pa_values else 0.0,
        total_tackles=sum(s.tackles for s in stats),
        total_interceptions=sum(s.interceptions for s in stats),
    )

    try:
        cache_set(key, result.model_dump(), ttl=300)
    except Exception:
        logger.warning("Failed to cache summary for player %s", player_id)

    return result


def get_player_match_trend(
    db: Session,
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[MatchStats]:
    """Return all matches for a player in chronological order (for charting)."""
    query = db.query(MatchStats).filter(
        MatchStats.player_id == player_id,
        MatchStats.opponent != "SEASON_SUMMARY",
    )
    if competition:
        query = query.filter(MatchStats.competition.ilike(f"%{competition}%"))
    if date_from:
        query = query.filter(MatchStats.match_date >= date_from)
    if date_to:
        query = query.filter(MatchStats.match_date <= date_to)

    # Note: trend data is cached at the dashboard composite level (player_dashboard:{pid}:*).
    # Individual trend caching not needed since it's lightweight and always bundled.
    return query.order_by(MatchStats.match_date.asc()).all()


def get_distinct_competitions(db: Session, player_id: int) -> list[str]:
    """Return list of unique competitions a player has stats in (cached)."""
    key = f"competitions:{player_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached

    # Try normalized path first (match -> competition)
    fk_rows = (
        db.query(Competition.name)
        .join(Match, Match.competition_id == Competition.id)
        .join(MatchStats, MatchStats.match_id == Match.id)
        .filter(MatchStats.player_id == player_id)
        .distinct()
        .all()
    )
    if fk_rows:
        result = [r[0] for r in fk_rows]
    else:
        # Fallback to string column
        rows = (
            db.query(MatchStats.competition)
            .filter(
                MatchStats.player_id == player_id,
                MatchStats.opponent != "SEASON_SUMMARY",
            )
            .distinct()
            .all()
        )
        result = [r[0] for r in rows]

    try:
        cache_set(key, result, ttl=600)
    except Exception:
        logger.warning("Failed to cache competitions for player %s", player_id)

    return result


def get_distinct_opponents(db: Session, player_id: int) -> list[str]:
    """Return list of unique opponents a player has faced (cached)."""
    key = f"opponents:{player_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached

    rows = (
        db.query(MatchStats.opponent)
        .filter(
            MatchStats.player_id == player_id,
            MatchStats.opponent != "SEASON_SUMMARY",
        )
        .distinct()
        .order_by(MatchStats.opponent)
        .all()
    )
    result = [r[0] for r in rows]

    try:
        cache_set(key, result, ttl=600)
    except Exception:
        logger.warning("Failed to cache opponents for player %s", player_id)

    return result


