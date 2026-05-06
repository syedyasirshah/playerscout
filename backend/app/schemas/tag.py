from datetime import datetime

from pydantic import BaseModel


class TagBase(BaseModel):
    name: str
    color: str = "#3b82f6"


class TagCreate(TagBase):
    pass


class TagResponse(TagBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TagListResponse(BaseModel):
    items: list[TagResponse]
    total: int
    page: int
    size: int
    pages: int
