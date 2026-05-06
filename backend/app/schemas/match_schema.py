from datetime import date, datetime

from pydantic import BaseModel


class MatchResponse(BaseModel):
    id: int
    external_id: int | None = None
    competition_id: int | None = None
    competition_name: str | None = None
    home_team_id: int | None = None
    home_team_name: str | None = None
    away_team_id: int | None = None
    away_team_name: str | None = None
    match_date: date | None = None
    matchday: int | None = None
    status: str = "FINISHED"
    home_score: int | None = None
    away_score: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MatchListResponse(BaseModel):
    items: list[MatchResponse]
    total: int
    page: int
    size: int
    pages: int
