from datetime import date, datetime

from pydantic import BaseModel


class MatchStatsBase(BaseModel):
    match_date: date
    opponent: str
    competition: str
    venue: str = "N/A"
    result: str = ""
    is_starter: bool = True
    minutes_played: int = 0
    goals: int = 0
    assists: int = 0
    xg: float | None = None
    xa: float | None = None
    shots: int = 0
    shots_on_target: int = 0
    passes_completed: int = 0
    passes_attempted: int = 0
    pass_accuracy: float = 0.0
    key_passes: int = 0
    crosses: int = 0
    long_balls: int = 0
    dribbles_completed: int = 0
    dribbles_attempted: int = 0
    touches: int = 0
    fouls_drawn: int = 0
    tackles: int = 0
    interceptions: int = 0
    clearances: int = 0
    blocks: int = 0
    aerial_duels_won: int = 0
    aerial_duels_lost: int = 0
    yellow_cards: int = 0
    red_cards: int = 0
    fouls_committed: int = 0
    rating: float = 0.0


class MatchStatsCreate(MatchStatsBase):
    player_id: int
    external_match_id: str | None = None


class MatchStatsUpdate(BaseModel):
    minutes_played: int | None = None
    goals: int | None = None
    assists: int | None = None
    xg: float | None = None
    xa: float | None = None
    shots: int | None = None
    shots_on_target: int | None = None
    passes_completed: int | None = None
    passes_attempted: int | None = None
    pass_accuracy: float | None = None
    key_passes: int | None = None
    crosses: int | None = None
    long_balls: int | None = None
    dribbles_completed: int | None = None
    dribbles_attempted: int | None = None
    touches: int | None = None
    fouls_drawn: int | None = None
    tackles: int | None = None
    interceptions: int | None = None
    clearances: int | None = None
    blocks: int | None = None
    aerial_duels_won: int | None = None
    aerial_duels_lost: int | None = None
    yellow_cards: int | None = None
    red_cards: int | None = None
    fouls_committed: int | None = None
    rating: float | None = None
    result: str | None = None
    venue: str | None = None
    is_starter: bool | None = None


class MatchStatsResponse(MatchStatsBase):
    id: int
    player_id: int
    match_id: int | None = None
    external_match_id: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MatchStatsListResponse(BaseModel):
    items: list[MatchStatsResponse]
    total: int
    page: int
    size: int
    pages: int


class MatchStatsFilter(BaseModel):
    competition: str | None = None
    opponent: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    venue: str | None = None


class MatchTrendPoint(BaseModel):
    match_date: date
    opponent: str
    competition: str
    minutes_played: int
    goals: int
    assists: int
    xg: float | None
    xa: float | None
    shots: int
    key_passes: int
    rating: float


class MatchTrendResponse(BaseModel):
    player_id: int
    points: list[MatchTrendPoint]
    total_matches: int


class PlayerSeasonSummary(BaseModel):
    player_id: int
    player_name: str
    competition: str | None
    matches_played: int
    total_minutes: int
    total_goals: int
    total_assists: int
    avg_xg: float | None
    avg_xa: float | None
    avg_rating: float
    total_yellow_cards: int
    total_red_cards: int
    avg_pass_accuracy: float
    total_tackles: int
    total_interceptions: int
