"""Initial schema with players, tags, match_stats, alerts, value_predictions

Revision ID: 001
Revises:
Create Date: 2026-04-03
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True, index=True),
        sa.Column("color", sa.String(7), nullable=False, server_default="#3b82f6"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "players",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("nationality", sa.String(100), nullable=False),
        sa.Column("position", sa.String(10), nullable=False, index=True),
        sa.Column("current_club", sa.String(200), nullable=False, index=True),
        sa.Column("league", sa.String(200), nullable=False, server_default=""),
        sa.Column("market_value", sa.Float(), server_default="0"),
        sa.Column("contract_end", sa.Date(), nullable=True),
        sa.Column("photo_url", sa.String(500), nullable=True),
        sa.Column("is_tracked", sa.Boolean(), server_default="false", index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "player_tags",
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "match_stats",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id"), nullable=False, index=True),
        sa.Column("match_date", sa.Date(), nullable=False),
        sa.Column("opponent", sa.String(200), nullable=False),
        sa.Column("competition", sa.String(200), nullable=False),
        sa.Column("minutes_played", sa.Integer(), server_default="0"),
        sa.Column("goals", sa.Integer(), server_default="0"),
        sa.Column("assists", sa.Integer(), server_default="0"),
        sa.Column("shots", sa.Integer(), server_default="0"),
        sa.Column("shots_on_target", sa.Integer(), server_default="0"),
        sa.Column("passes_completed", sa.Integer(), server_default="0"),
        sa.Column("pass_accuracy", sa.Float(), server_default="0"),
        sa.Column("key_passes", sa.Integer(), server_default="0"),
        sa.Column("dribbles_completed", sa.Integer(), server_default="0"),
        sa.Column("tackles", sa.Integer(), server_default="0"),
        sa.Column("interceptions", sa.Integer(), server_default="0"),
        sa.Column("aerial_duels_won", sa.Integer(), server_default="0"),
        sa.Column("rating", sa.Float(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id"), nullable=False, index=True),
        sa.Column("alert_type", sa.String(50), nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("is_read", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "value_predictions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id"), nullable=False, index=True),
        sa.Column("current_value", sa.Float(), nullable=False),
        sa.Column("predicted_value_3m", sa.Float(), nullable=False),
        sa.Column("predicted_value_6m", sa.Float(), nullable=False),
        sa.Column("predicted_value_12m", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("trend", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("value_predictions")
    op.drop_table("alerts")
    op.drop_table("match_stats")
    op.drop_table("player_tags")
    op.drop_table("players")
    op.drop_table("tags")
