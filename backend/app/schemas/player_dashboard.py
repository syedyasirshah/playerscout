from pydantic import BaseModel

from app.schemas.match_stats import MatchTrendResponse, PlayerSeasonSummary
from app.schemas.metrics import PlayerMetrics
from app.schemas.player import PlayerResponse


class PlayerDashboard(BaseModel):
    player: PlayerResponse
    metrics: PlayerMetrics | None = None
    summary: PlayerSeasonSummary | None = None
    trend: MatchTrendResponse
    competitions: list[str] = []
    prediction: dict | None = None
