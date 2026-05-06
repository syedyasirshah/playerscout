from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PerformancePrediction(Base):
    __tablename__ = "performance_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id"), index=True
    )
    predicted_rating: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_rating_low: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_rating_high: Mapped[float] = mapped_column(Float, nullable=False)
    trend: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    model_used: Mapped[str] = mapped_column(String(50), nullable=False)
    features_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cluster_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    similar_player_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    player: Mapped["Player"] = relationship(back_populates="performance_predictions")
