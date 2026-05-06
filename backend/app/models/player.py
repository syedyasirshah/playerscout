from datetime import date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

player_tags = Table(
    "player_tags",
    Base.metadata,
    Column("player_id", Integer, ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#3b82f6")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    players: Mapped[list["Player"]] = relationship(
        secondary=player_tags, back_populates="tags"
    )


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    nationality: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    team_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("teams.id"), nullable=True, index=True
    )
    current_club: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    league: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    market_value: Mapped[float] = mapped_column(Float, default=0)
    contract_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_tracked: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    tags: Mapped[list["Tag"]] = relationship(
        secondary=player_tags, back_populates="players", lazy="selectin"
    )
    team: Mapped["Team | None"] = relationship(back_populates="players")
    match_stats: Mapped[list["MatchStats"]] = relationship(back_populates="player")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="player")
    value_predictions: Mapped[list["ValuePrediction"]] = relationship(
        back_populates="player"
    )
    performance_predictions: Mapped[list["PerformancePrediction"]] = relationship(
        back_populates="player"
    )
    aggregated_metrics: Mapped[list["AggregatedMetrics"]] = relationship(
        back_populates="player"
    )

    @property
    def team_name(self) -> str | None:
        return self.team.name if self.team else None
