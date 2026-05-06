from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MatchStats(Base):
    __tablename__ = "player_match_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    player_id: Mapped[int] = mapped_column(Integer, ForeignKey("players.id"), index=True)
    match_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("matches.id"), nullable=True, index=True
    )
    external_match_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    match_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    opponent: Mapped[str] = mapped_column(String(200), nullable=False)
    competition: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    venue: Mapped[str] = mapped_column(String(10), nullable=False, default="N/A")  # HOME / AWAY / N/A
    result: Mapped[str] = mapped_column(String(10), nullable=False, default="")  # e.g. "2-1"
    is_starter: Mapped[bool] = mapped_column(Boolean, default=True)

    # Playing time
    minutes_played: Mapped[int] = mapped_column(Integer, default=0)

    # Attacking
    goals: Mapped[int] = mapped_column(Integer, default=0)
    assists: Mapped[int] = mapped_column(Integer, default=0)
    xg: Mapped[float | None] = mapped_column(Float, nullable=True)
    xa: Mapped[float | None] = mapped_column(Float, nullable=True)
    shots: Mapped[int] = mapped_column(Integer, default=0)
    shots_on_target: Mapped[int] = mapped_column(Integer, default=0)

    # Passing
    passes_completed: Mapped[int] = mapped_column(Integer, default=0)
    passes_attempted: Mapped[int] = mapped_column(Integer, default=0)
    pass_accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    key_passes: Mapped[int] = mapped_column(Integer, default=0)
    crosses: Mapped[int] = mapped_column(Integer, default=0)
    long_balls: Mapped[int] = mapped_column(Integer, default=0)

    # Dribbling / Possession
    dribbles_completed: Mapped[int] = mapped_column(Integer, default=0)
    dribbles_attempted: Mapped[int] = mapped_column(Integer, default=0)
    touches: Mapped[int] = mapped_column(Integer, default=0)
    fouls_drawn: Mapped[int] = mapped_column(Integer, default=0)

    # Defensive
    tackles: Mapped[int] = mapped_column(Integer, default=0)
    interceptions: Mapped[int] = mapped_column(Integer, default=0)
    clearances: Mapped[int] = mapped_column(Integer, default=0)
    blocks: Mapped[int] = mapped_column(Integer, default=0)
    aerial_duels_won: Mapped[int] = mapped_column(Integer, default=0)
    aerial_duels_lost: Mapped[int] = mapped_column(Integer, default=0)

    # Discipline
    yellow_cards: Mapped[int] = mapped_column(Integer, default=0)
    red_cards: Mapped[int] = mapped_column(Integer, default=0)
    fouls_committed: Mapped[int] = mapped_column(Integer, default=0)

    # Rating
    rating: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="match_stats")
    match: Mapped["Match | None"] = relationship(back_populates="player_match_stats")
