from pydantic import BaseModel


class Per90Stats(BaseModel):
    goals: float = 0.0
    assists: float = 0.0
    xg: float = 0.0
    xa: float = 0.0
    shots: float = 0.0
    shots_on_target: float = 0.0
    key_passes: float = 0.0
    crosses: float = 0.0
    long_balls: float = 0.0
    dribbles_completed: float = 0.0
    tackles: float = 0.0
    interceptions: float = 0.0
    clearances: float = 0.0
    blocks: float = 0.0
    aerial_duels_won: float = 0.0
    fouls_drawn: float = 0.0
    fouls_committed: float = 0.0
    passes_completed: float = 0.0
    total_minutes: int = 0
    matches_used: int = 0


class RollingAverages(BaseModel):
    goals: float = 0.0
    assists: float = 0.0
    xg: float | None = None
    xa: float | None = None
    shots: float = 0.0
    key_passes: float = 0.0
    tackles: float = 0.0
    interceptions: float = 0.0
    pass_accuracy: float = 0.0
    rating: float = 0.0
    minutes_played: float = 0.0
    matches_in_window: int = 0


class FormIndex(BaseModel):
    score: float = 0.0
    trend: str = "stable"  # "rising" | "stable" | "declining"
    matches_used: int = 0


class PositionNormalized(BaseModel):
    position: str
    stats: dict[str, float] = {}  # stat_name -> normalized score (1.0 = position average)


class CompositeRating(BaseModel):
    overall: int = 0
    attack_score: int = 0
    creativity_score: int = 0
    defense_score: int = 0
    attack_weight: float = 0.0
    creativity_weight: float = 0.0
    defense_weight: float = 0.0


class PlayerMetrics(BaseModel):
    player_id: int
    player_name: str
    position: str
    competition: str | None = None
    per90: Per90Stats
    rolling_averages: RollingAverages
    form_index: FormIndex
    position_normalized: PositionNormalized
    composite_rating: CompositeRating = CompositeRating()
