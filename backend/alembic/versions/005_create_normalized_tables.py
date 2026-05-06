"""Create normalized tables (teams, competitions, matches, aggregated_metrics)
and add performance_predictions. Add FK columns to players and match_stats.
Rename match_stats -> player_match_stats.

Revision ID: 005
Revises: 003
Create Date: 2026-04-07
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- performance_predictions (was missing migration 004) ---
    op.create_table(
        "performance_predictions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id"), nullable=False, index=True),
        sa.Column("predicted_rating", sa.Float(), nullable=False),
        sa.Column("predicted_rating_low", sa.Float(), nullable=False),
        sa.Column("predicted_rating_high", sa.Float(), nullable=False),
        sa.Column("trend", sa.String(20), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_used", sa.String(50), nullable=False),
        sa.Column("features_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cluster_id", sa.Integer(), nullable=True),
        sa.Column("similar_player_ids", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), index=True),
    )

    # --- teams ---
    op.create_table(
        "teams",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("external_id", sa.Integer(), nullable=True, unique=True, index=True),
        sa.Column("name", sa.String(200), nullable=False, unique=True, index=True),
        sa.Column("short_name", sa.String(50), nullable=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("crest_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- competitions ---
    op.create_table(
        "competitions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("external_id", sa.Integer(), nullable=True, unique=True, index=True),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("code", sa.String(10), nullable=True, unique=True, index=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("type", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- matches ---
    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("external_id", sa.Integer(), nullable=True, unique=True, index=True),
        sa.Column("competition_id", sa.Integer(), sa.ForeignKey("competitions.id"), nullable=False, index=True),
        sa.Column("home_team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False, index=True),
        sa.Column("away_team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False, index=True),
        sa.Column("match_date", sa.Date(), nullable=False, index=True),
        sa.Column("matchday", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="FINISHED"),
        sa.Column("home_score", sa.Integer(), nullable=True),
        sa.Column("away_score", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # --- aggregated_metrics ---
    op.create_table(
        "aggregated_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id"), nullable=False, index=True),
        sa.Column("competition_id", sa.Integer(), sa.ForeignKey("competitions.id"), nullable=True, index=True),
        sa.Column("period_type", sa.String(20), nullable=False),
        # Per-90 stats (18)
        sa.Column("p90_goals", sa.Float(), server_default="0"),
        sa.Column("p90_assists", sa.Float(), server_default="0"),
        sa.Column("p90_xg", sa.Float(), server_default="0"),
        sa.Column("p90_xa", sa.Float(), server_default="0"),
        sa.Column("p90_shots", sa.Float(), server_default="0"),
        sa.Column("p90_shots_on_target", sa.Float(), server_default="0"),
        sa.Column("p90_key_passes", sa.Float(), server_default="0"),
        sa.Column("p90_crosses", sa.Float(), server_default="0"),
        sa.Column("p90_long_balls", sa.Float(), server_default="0"),
        sa.Column("p90_dribbles_completed", sa.Float(), server_default="0"),
        sa.Column("p90_tackles", sa.Float(), server_default="0"),
        sa.Column("p90_interceptions", sa.Float(), server_default="0"),
        sa.Column("p90_clearances", sa.Float(), server_default="0"),
        sa.Column("p90_blocks", sa.Float(), server_default="0"),
        sa.Column("p90_aerial_duels_won", sa.Float(), server_default="0"),
        sa.Column("p90_fouls_drawn", sa.Float(), server_default="0"),
        sa.Column("p90_fouls_committed", sa.Float(), server_default="0"),
        sa.Column("p90_passes_completed", sa.Float(), server_default="0"),
        sa.Column("total_minutes", sa.Integer(), server_default="0"),
        sa.Column("matches_used", sa.Integer(), server_default="0"),
        # Rolling averages (11)
        sa.Column("roll_goals", sa.Float(), server_default="0"),
        sa.Column("roll_assists", sa.Float(), server_default="0"),
        sa.Column("roll_xg", sa.Float(), nullable=True),
        sa.Column("roll_xa", sa.Float(), nullable=True),
        sa.Column("roll_shots", sa.Float(), server_default="0"),
        sa.Column("roll_key_passes", sa.Float(), server_default="0"),
        sa.Column("roll_tackles", sa.Float(), server_default="0"),
        sa.Column("roll_interceptions", sa.Float(), server_default="0"),
        sa.Column("roll_pass_accuracy", sa.Float(), server_default="0"),
        sa.Column("roll_rating", sa.Float(), server_default="0"),
        sa.Column("roll_minutes_played", sa.Float(), server_default="0"),
        # Form index
        sa.Column("form_score", sa.Float(), server_default="0"),
        sa.Column("form_trend", sa.String(20), server_default="stable"),
        # Composite rating
        sa.Column("composite_overall", sa.Integer(), server_default="0"),
        sa.Column("composite_attack", sa.Integer(), server_default="0"),
        sa.Column("composite_creativity", sa.Integer(), server_default="0"),
        sa.Column("composite_defense", sa.Integer(), server_default="0"),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("player_id", "competition_id", "period_type", name="uq_agg_metrics_player_comp_period"),
    )

    # --- Add FK columns to existing tables ---
    op.add_column("players", sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=True, index=True))
    op.add_column("match_stats", sa.Column("match_id", sa.Integer(), sa.ForeignKey("matches.id"), nullable=True, index=True))

    # --- Rename table ---
    op.rename_table("match_stats", "player_match_stats")


def downgrade() -> None:
    op.rename_table("player_match_stats", "match_stats")
    op.drop_column("match_stats", "match_id")
    op.drop_column("players", "team_id")
    op.drop_table("aggregated_metrics")
    op.drop_table("matches")
    op.drop_table("competitions")
    op.drop_table("teams")
    op.drop_table("performance_predictions")
