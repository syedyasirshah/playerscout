import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.config import settings
from app.core.database import get_db
from app.core.redis import cache_get, cache_set
from app.models.team import Team
from app.schemas.team import TeamListResponse, TeamResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("", response_model=TeamListResponse)
def list_teams(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    country: str | None = None,
    db: Session = Depends(get_db),
):
    cache_key = f"teams:list:{page}:{size}:{search or 'all'}:{country or 'all'}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    query = select(Team)
    if search:
        query = query.where(Team.name.ilike(f"%{search}%"))
    if country:
        query = query.where(Team.country == country)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar() or 0
    items = (
        db.execute(
            query.order_by(Team.name)
            .offset((page - 1) * size)
            .limit(size)
        )
        .scalars()
        .all()
    )

    result = TeamListResponse(
        items=[TeamResponse.model_validate(t) for t in items],
        **paginate_info(total, page, size),
    )

    try:
        cache_set(cache_key, result.model_dump(), ttl=settings.CACHE_TTL_LONG)
    except Exception:
        logger.warning("Failed to cache teams list")

    return result


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.execute(select(Team).where(Team.id == team_id)).scalar_one_or_none()
    if not team:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Team not found")
    return TeamResponse.model_validate(team)
