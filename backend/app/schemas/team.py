from datetime import datetime

from pydantic import BaseModel


class TeamResponse(BaseModel):
    id: int
    external_id: int | None = None
    name: str
    short_name: str | None = None
    country: str | None = None
    crest_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TeamListResponse(BaseModel):
    items: list[TeamResponse]
    total: int
    page: int
    size: int
    pages: int
