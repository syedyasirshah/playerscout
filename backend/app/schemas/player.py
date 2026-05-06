from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.tag import TagResponse


class PlayerBase(BaseModel):
    name: str
    age: int
    nationality: str
    position: str
    current_club: str
    league: str = ""
    market_value: float = 0
    contract_end: date | None = None
    photo_url: str | None = None


class PlayerCreate(PlayerBase):
    tag_ids: list[int] = []


class PlayerUpdate(BaseModel):
    name: str | None = None
    age: int | None = None
    nationality: str | None = None
    position: str | None = None
    current_club: str | None = None
    league: str | None = None
    market_value: float | None = None
    contract_end: date | None = None
    photo_url: str | None = None


class PlayerResponse(PlayerBase):
    id: int
    team_id: int | None = None
    team_name: str | None = None
    is_tracked: bool
    tags: list[TagResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PlayerListResponse(BaseModel):
    items: list[PlayerResponse]
    total: int
    page: int
    size: int
    pages: int
