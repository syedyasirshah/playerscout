"""Expand match_stats with xG, xA, venue, result, discipline, and detailed stats

Revision ID: 003
Revises: 002
Create Date: 2026-04-04
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # New columns on match_stats
    op.add_column("match_stats", sa.Column("external_match_id", sa.String(100), nullable=True, index=True))
    op.add_column("match_stats", sa.Column("venue", sa.String(10), nullable=False, server_default="N/A"))
    op.add_column("match_stats", sa.Column("result", sa.String(10), nullable=False, server_default=""))
    op.add_column("match_stats", sa.Column("is_starter", sa.Boolean(), server_default="true"))
    op.add_column("match_stats", sa.Column("xg", sa.Float(), nullable=True))
    op.add_column("match_stats", sa.Column("xa", sa.Float(), nullable=True))
    op.add_column("match_stats", sa.Column("passes_attempted", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("crosses", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("long_balls", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("dribbles_attempted", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("touches", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("fouls_drawn", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("clearances", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("blocks", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("aerial_duels_lost", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("yellow_cards", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("red_cards", sa.Integer(), server_default="0"))
    op.add_column("match_stats", sa.Column("fouls_committed", sa.Integer(), server_default="0"))

    # Add indexes for filtering
    op.create_index("ix_match_stats_match_date", "match_stats", ["match_date"])
    op.create_index("ix_match_stats_competition", "match_stats", ["competition"])


def downgrade() -> None:
    op.drop_index("ix_match_stats_competition")
    op.drop_index("ix_match_stats_match_date")
    for col in [
        "external_match_id", "venue", "result", "is_starter", "xg", "xa",
        "passes_attempted", "crosses", "long_balls", "dribbles_attempted",
        "touches", "fouls_drawn", "clearances", "blocks", "aerial_duels_lost",
        "yellow_cards", "red_cards", "fouls_committed",
    ]:
        op.drop_column("match_stats", col)
