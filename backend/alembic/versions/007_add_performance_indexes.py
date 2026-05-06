"""Add performance indexes for frequently queried columns.

Revision ID: 007
Revises: 006
Create Date: 2026-04-12
"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy import text

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Single-column indexes
    op.create_index("ix_players_updated_at", "players", ["updated_at"])
    op.create_index("ix_pms_opponent", "player_match_stats", ["opponent"])
    op.create_index(
        "ix_pp_predicted_rating", "performance_predictions", ["predicted_rating"]
    )
    op.create_index("ix_alerts_is_read", "alerts", ["is_read"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])

    # Composite indexes (use raw SQL for DESC ordering)
    op.execute(text(
        "CREATE INDEX ix_pms_player_date ON player_match_stats (player_id, match_date DESC)"
    ))
    op.create_index(
        "ix_alerts_player_read", "alerts", ["player_id", "is_read"]
    )
    op.execute(text(
        "CREATE INDEX ix_pp_player_created ON performance_predictions (player_id, created_at DESC)"
    ))


def downgrade() -> None:
    op.drop_index("ix_pp_player_created", table_name="performance_predictions")
    op.drop_index("ix_alerts_player_read", table_name="alerts")
    op.drop_index("ix_pms_player_date", table_name="player_match_stats")
    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_alerts_is_read", table_name="alerts")
    op.drop_index("ix_pp_predicted_rating", table_name="performance_predictions")
    op.drop_index("ix_pms_opponent", table_name="player_match_stats")
    op.drop_index("ix_players_updated_at", table_name="players")
