from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.player import (
    PlayerCreate,
    PlayerListResponse,
    PlayerResponse,
    PlayerUpdate,
)
from app.schemas.player_dashboard import PlayerDashboard
from app.schemas.tag import TagCreate, TagResponse
from app.services import player_dashboard_service, player_service

router = APIRouter(prefix="/players", tags=["players"])


@router.get("", response_model=PlayerListResponse)
def list_players(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    position: str | None = None,
    tracked: bool = False,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    players, total = player_service.get_players(
        db, page=page, size=size, position=position, tracked_only=tracked, search=q
    )
    from app.api.utils import paginate_info
    info = paginate_info(total, page, size)
    return PlayerListResponse(items=players, **info)


@router.get("/search", response_model=PlayerListResponse)
def search_players(
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    from app.api.utils import paginate_info
    players, total = player_service.search_players(db, q, page=page, size=size)
    info = paginate_info(total, page, size)
    return PlayerListResponse(items=players, **info)


@router.get("/{player_id}/dashboard", response_model=PlayerDashboard)
def get_player_dashboard(
    player_id: int,
    competition: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    """Composite endpoint returning all player dashboard data in one call."""
    dashboard = player_dashboard_service.get_player_dashboard(
        db, player_id, competition=competition,
        date_from=date_from, date_to=date_to,
    )
    if not dashboard:
        raise HTTPException(status_code=404, detail="Player not found")
    return dashboard


@router.get("/{player_id}", response_model=PlayerResponse)
def get_player(player_id: int, db: Session = Depends(get_db)):
    player = player_service.get_player(db, player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.post("", response_model=PlayerResponse, status_code=201)
def create_player(data: PlayerCreate, db: Session = Depends(get_db)):
    return player_service.create_player(db, data)


@router.patch("/{player_id}", response_model=PlayerResponse)
def update_player(player_id: int, data: PlayerUpdate, db: Session = Depends(get_db)):
    player = player_service.update_player(db, player_id, data)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.delete("/{player_id}", status_code=204)
def delete_player(player_id: int, db: Session = Depends(get_db)):
    if not player_service.delete_player(db, player_id):
        raise HTTPException(status_code=404, detail="Player not found")


@router.post("/{player_id}/track", response_model=PlayerResponse)
def track_player(player_id: int, db: Session = Depends(get_db)):
    player = player_service.track_player(db, player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.post("/{player_id}/untrack", response_model=PlayerResponse)
def untrack_player(player_id: int, db: Session = Depends(get_db)):
    player = player_service.untrack_player(db, player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.put("/{player_id}/tags", response_model=PlayerResponse)
def assign_tags(player_id: int, tag_ids: list[int], db: Session = Depends(get_db)):
    player = player_service.assign_tags(db, player_id, tag_ids)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player


@router.delete("/{player_id}/tags/{tag_id}", response_model=PlayerResponse)
def remove_tag(player_id: int, tag_id: int, db: Session = Depends(get_db)):
    player = player_service.remove_tag(db, player_id, tag_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player
