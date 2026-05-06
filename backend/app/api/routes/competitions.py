import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.config import settings
from app.core.database import get_db
from app.core.redis import cache_get, cache_set
from app.models.competition import Competition
from app.schemas.competition import CompetitionListResponse, CompetitionResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/competitions", tags=["competitions"])


@router.get("", response_model=CompetitionListResponse)
def list_competitions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    country: str | None = None,
    type: str | None = None,
    db: Session = Depends(get_db),
):
    cache_key = f"competitions:list:{page}:{size}:{search or 'all'}:{country or 'all'}:{type or 'all'}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    query = select(Competition)
    if search:
        query = query.where(Competition.name.ilike(f"%{search}%"))
    if country:
        query = query.where(Competition.country == country)
    if type:
        query = query.where(Competition.type == type)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar() or 0
    items = (
        db.execute(
            query.order_by(Competition.name)
            .offset((page - 1) * size)
            .limit(size)
        )
        .scalars()
        .all()
    )

    result = CompetitionListResponse(
        items=[CompetitionResponse.model_validate(c) for c in items],
        **paginate_info(total, page, size),
    )

    try:
        cache_set(cache_key, result.model_dump(), ttl=settings.CACHE_TTL_LONG)
    except Exception:
        logger.warning("Failed to cache competitions list")

    return result


@router.get("/{competition_id}", response_model=CompetitionResponse)
def get_competition(competition_id: int, db: Session = Depends(get_db)):
    comp = db.execute(
        select(Competition).where(Competition.id == competition_id)
    ).scalar_one_or_none()
    if not comp:
        raise HTTPException(status_code=404, detail="Competition not found")
    return CompetitionResponse.model_validate(comp)
