from datetime import datetime

from pydantic import BaseModel


class IngestionTrigger(BaseModel):
    competition_code: str
    date_from: str | None = None
    date_to: str | None = None


class TeamSquadTrigger(BaseModel):
    team_id: int


class IngestionLogResponse(BaseModel):
    id: int
    job_type: str
    status: str
    source: str
    records_fetched: int
    records_created: int
    records_updated: int
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class IngestionLogListResponse(BaseModel):
    items: list[IngestionLogResponse]
    total: int
    page: int
    size: int
    pages: int


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
