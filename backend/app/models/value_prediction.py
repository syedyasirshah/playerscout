from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ValuePrediction(Base):
    __tablename__ = "value_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    player_id: Mapped[int] = mapped_column(Integer, ForeignKey("players.id"), index=True)
    current_value: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_value_3m: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_value_6m: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_value_12m: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    trend: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="value_predictions")
