from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AggregatedMetrics(Base):
    __tablename__ = "aggregated_metrics"
    __table_args__ = (
        UniqueConstraint(
            "player_id", "competition_id", "period_type",
            name="uq_agg_metrics_player_comp_period",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id"), nullable=False, index=True
    )
    competition_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("competitions.id"), nullable=True, index=True
    )
    period_type: Mapped[str] = mapped_column(String(20), nullable=False)

    # Per-90 stats (18)
    p90_goals: Mapped[float] = mapped_column(Float, default=0.0)
    p90_assists: Mapped[float] = mapped_column(Float, default=0.0)
    p90_xg: Mapped[float] = mapped_column(Float, default=0.0)
    p90_xa: Mapped[float] = mapped_column(Float, default=0.0)
    p90_shots: Mapped[float] = mapped_column(Float, default=0.0)
    p90_shots_on_target: Mapped[float] = mapped_column(Float, default=0.0)
    p90_key_passes: Mapped[float] = mapped_column(Float, default=0.0)
    p90_crosses: Mapped[float] = mapped_column(Float, default=0.0)
    p90_long_balls: Mapped[float] = mapped_column(Float, default=0.0)
    p90_dribbles_completed: Mapped[float] = mapped_column(Float, default=0.0)
    p90_tackles: Mapped[float] = mapped_column(Float, default=0.0)
    p90_interceptions: Mapped[float] = mapped_column(Float, default=0.0)
    p90_clearances: Mapped[float] = mapped_column(Float, default=0.0)
    p90_blocks: Mapped[float] = mapped_column(Float, default=0.0)
    p90_aerial_duels_won: Mapped[float] = mapped_column(Float, default=0.0)
    p90_fouls_drawn: Mapped[float] = mapped_column(Float, default=0.0)
    p90_fouls_committed: Mapped[float] = mapped_column(Float, default=0.0)
    p90_passes_completed: Mapped[float] = mapped_column(Float, default=0.0)
    total_minutes: Mapped[int] = mapped_column(Integer, default=0)
    matches_used: Mapped[int] = mapped_column(Integer, default=0)

    # Rolling averages (11)
    roll_goals: Mapped[float] = mapped_column(Float, default=0.0)
    roll_assists: Mapped[float] = mapped_column(Float, default=0.0)
    roll_xg: Mapped[float | None] = mapped_column(Float, nullable=True)
    roll_xa: Mapped[float | None] = mapped_column(Float, nullable=True)
    roll_shots: Mapped[float] = mapped_column(Float, default=0.0)
    roll_key_passes: Mapped[float] = mapped_column(Float, default=0.0)
    roll_tackles: Mapped[float] = mapped_column(Float, default=0.0)
    roll_interceptions: Mapped[float] = mapped_column(Float, default=0.0)
    roll_pass_accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    roll_rating: Mapped[float] = mapped_column(Float, default=0.0)
    roll_minutes_played: Mapped[float] = mapped_column(Float, default=0.0)

    # Form index
    form_score: Mapped[float] = mapped_column(Float, default=0.0)
    form_trend: Mapped[str] = mapped_column(String(20), default="stable")

    # Composite rating
    composite_overall: Mapped[int] = mapped_column(Integer, default=0)
    composite_attack: Mapped[int] = mapped_column(Integer, default=0)
    composite_creativity: Mapped[int] = mapped_column(Integer, default=0)
    composite_defense: Mapped[int] = mapped_column(Integer, default=0)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="aggregated_metrics")
    competition: Mapped["Competition | None"] = relationship(
        back_populates="aggregated_metrics"
    )
