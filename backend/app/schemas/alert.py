from datetime import datetime

from pydantic import BaseModel


class AlertResponse(BaseModel):
    id: int
    player_id: int
    player_name: str
    alert_type: str
    message: str
    severity: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertListResponse(BaseModel):
    items: list[AlertResponse]
    total: int
    page: int
    size: int
    pages: int


class AlertScanResponse(BaseModel):
    task_id: str
    status: str
