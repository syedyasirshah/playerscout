from datetime import datetime

from pydantic import BaseModel


class SimilarPlayer(BaseModel):
    id: int
    name: str
    position: str
    current_club: str
    similarity_score: float

    model_config = {"from_attributes": True}


class PerformancePredictionResponse(BaseModel):
    player_id: int
    player_name: str
    predicted_rating: float
    predicted_rating_low: float
    predicted_rating_high: float
    trend: str
    confidence: float
    model_used: str
    similar_players: list[SimilarPlayer]
    matches_analyzed: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PredictionListItem(BaseModel):
    player_id: int
    player_name: str
    position: str
    current_club: str
    predicted_rating: float
    trend: str
    confidence: float
    created_at: datetime

    model_config = {"from_attributes": True}


class PredictionListResponse(BaseModel):
    items: list[PredictionListItem]
    total: int
    page: int
    size: int
    pages: int


class SimilarPlayerListResponse(BaseModel):
    items: list[SimilarPlayer]
    total: int
    page: int
    size: int
    pages: int


class TrainingResponse(BaseModel):
    task_id: str
    status: str
