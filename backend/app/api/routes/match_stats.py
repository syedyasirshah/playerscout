from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.match_stats import (
    MatchStatsCreate,
    MatchStatsListResponse,
    MatchStatsResponse,
    MatchStatsUpdate,
    MatchTrendPoint,
    MatchTrendResponse,
    PlayerSeasonSummary,
)
from app.schemas.metrics import PlayerMetrics
from app.services import match_stats_service, metrics_service

router = APIRouter(tags=["match-stats"])


# --- Player match history ---

@router.get(
    "/players/{player_id}/matches",
    response_model=MatchStatsListResponse,
)
def list_player_matches(
    player_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    competition: str | None = None,
    opponent: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    venue: str | None = None,
    db: Session = Depends(get_db),
):
    """Get paginated match history for a player with optional filters."""
    items, total = match_stats_service.get_player_match_stats(
        db, player_id,
        page=page, size=size,
        competition=competition, opponent=opponent,
        date_from=date_from, date_to=date_to,
        venue=venue,
    )
    from app.api.utils import paginate_info
    info = paginate_info(total, page, size)
    return MatchStatsListResponse(items=items, **info)


@router.get(
    "/players/{player_id}/matches/summary",
    response_model=PlayerSeasonSummary,
)
def get_player_summary(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Get aggregated season summary for a player."""
    summary = match_stats_service.get_player_season_summary(
        db, player_id, competition, date_from=date_from, date_to=date_to,
    )
    if not summary:
        raise HTTPException(status_code=404, detail="Player not found")
    return summary


@router.get(
    "/players/{player_id}/matches/competitions",
    response_model=list[str],
)
def list_player_competitions(
    player_id: int,
    db: Session = Depends(get_db),
):
    """Get list of competitions the player has stats in."""
    return match_stats_service.get_distinct_competitions(db, player_id)


@router.get(
    "/players/{player_id}/matches/opponents",
    response_model=list[str],
)
def list_player_opponents(
    player_id: int,
    db: Session = Depends(get_db),
):
    """Get list of opponents the player has faced."""
    return match_stats_service.get_distinct_opponents(db, player_id)


@router.get(
    "/players/{player_id}/matches/metrics",
    response_model=PlayerMetrics,
)
def get_player_metrics(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Get computed performance metrics: per-90, rolling averages, form index, position-normalized."""
    metrics = metrics_service.get_player_metrics(
        db, player_id, competition, date_from=date_from, date_to=date_to,
    )
    if not metrics:
        raise HTTPException(status_code=404, detail="Player not found")
    return metrics


@router.get(
    "/players/{player_id}/matches/trend",
    response_model=MatchTrendResponse,
)
def get_player_trend(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Get match-by-match trend data for charting (chronological order)."""
    from app.models.player import Player

    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    stats = match_stats_service.get_player_match_trend(
        db, player_id, competition=competition, date_from=date_from, date_to=date_to,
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
        for s in stats
    ]
    return MatchTrendResponse(
        player_id=player_id,
        points=points,
        total_matches=len(points),
    )


# --- Flattened aliases (REST convenience) ---

@router.get(
    "/players/{player_id}/metrics",
    response_model=PlayerMetrics,
)
def get_player_metrics_alias(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Alias for /players/{id}/matches/metrics."""
    return get_player_metrics(player_id, competition, date_from, date_to, db)


@router.get(
    "/players/{player_id}/trend",
    response_model=MatchTrendResponse,
)
def get_player_trend_alias(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Alias for /players/{id}/matches/trend."""
    return get_player_trend(player_id, competition, date_from, date_to, db)


# --- CRUD for individual match stat records ---

@router.post("/match-stats", response_model=MatchStatsResponse, status_code=201)
def create_match_stat(data: MatchStatsCreate, db: Session = Depends(get_db)):
    """Manually add a match stat entry."""
    return match_stats_service.create_match_stat(db, data)


@router.post("/match-stats/bulk", response_model=dict)
def bulk_create_match_stats(
    items: list[MatchStatsCreate],
    db: Session = Depends(get_db),
):
    """Bulk create match stats (skips duplicates)."""
    created = match_stats_service.bulk_create_match_stats(db, items)
    return {"created": created, "submitted": len(items)}


@router.get("/match-stats/{stat_id}", response_model=MatchStatsResponse)
def get_match_stat(stat_id: int, db: Session = Depends(get_db)):
    stat = match_stats_service.get_match_stat(db, stat_id)
    if not stat:
        raise HTTPException(status_code=404, detail="Match stat not found")
    return stat


@router.patch("/match-stats/{stat_id}", response_model=MatchStatsResponse)
def update_match_stat(
    stat_id: int,
    data: MatchStatsUpdate,
    db: Session = Depends(get_db),
):
    stat = match_stats_service.update_match_stat(db, stat_id, data)
    if not stat:
        raise HTTPException(status_code=404, detail="Match stat not found")
    return stat


@router.delete("/match-stats/{stat_id}", status_code=204)
def delete_match_stat(stat_id: int, db: Session = Depends(get_db)):
    if not match_stats_service.delete_match_stat(db, stat_id):
        raise HTTPException(status_code=404, detail="Match stat not found")
