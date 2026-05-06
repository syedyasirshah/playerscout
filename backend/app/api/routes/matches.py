from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.database import get_db
from app.models.match import Match
from app.schemas.match_schema import MatchListResponse, MatchResponse

router = APIRouter(prefix="/matches", tags=["matches"])


def _match_to_response(match: Match) -> MatchResponse:
    return MatchResponse(
        id=match.id,
        external_id=match.external_id,
        competition_id=match.competition_id,
        competition_name=match.competition.name if match.competition else None,
        home_team_id=match.home_team_id,
        home_team_name=match.home_team.name if match.home_team else None,
        away_team_id=match.away_team_id,
        away_team_name=match.away_team.name if match.away_team else None,
        match_date=match.match_date,
        matchday=match.matchday,
        status=match.status,
        home_score=match.home_score,
        away_score=match.away_score,
        created_at=match.created_at,
    )


@router.get("", response_model=MatchListResponse)
def list_matches(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    competition_id: int | None = None,
    team_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    query = select(Match)
    if competition_id:
        query = query.where(Match.competition_id == competition_id)
    if team_id:
        query = query.where(
            (Match.home_team_id == team_id) | (Match.away_team_id == team_id)
        )
    if date_from:
        query = query.where(Match.match_date >= date_from)
    if date_to:
        query = query.where(Match.match_date <= date_to)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar() or 0
    items = (
        db.execute(
            query.order_by(Match.match_date.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        .scalars()
        .all()
    )

    return MatchListResponse(
        items=[_match_to_response(m) for m in items],
        **paginate_info(total, page, size),
    )


@router.get("/{match_id}", response_model=MatchResponse)
def get_match(match_id: int, db: Session = Depends(get_db)):
    match = db.execute(select(Match).where(Match.id == match_id)).scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return _match_to_response(match)
