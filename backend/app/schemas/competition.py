from datetime import datetime

from pydantic import BaseModel


class CompetitionResponse(BaseModel):
    id: int
    external_id: int | None = None
    name: str
    code: str | None = None
    country: str | None = None
    type: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CompetitionListResponse(BaseModel):
    items: list[CompetitionResponse]
    total: int
    page: int
    size: int
    pages: int
