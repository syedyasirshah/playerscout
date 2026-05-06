"""Backfill teams, competitions, and matches from existing string data.
Update FK columns on players and player_match_stats.

Revision ID: 006
Revises: 005
Create Date: 2026-04-07
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import text

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    # 1. Populate teams from players.current_club
    conn.execute(text("""
        INSERT INTO teams (name)
        SELECT DISTINCT current_club FROM players
        WHERE current_club IS NOT NULL AND current_club != ''
        ON CONFLICT (name) DO NOTHING
    """))

    # 2. Populate teams from player_match_stats.opponent (excluding SEASON_SUMMARY)
    conn.execute(text("""
        INSERT INTO teams (name)
        SELECT DISTINCT opponent FROM player_match_stats
        WHERE opponent IS NOT NULL AND opponent != '' AND opponent != 'SEASON_SUMMARY'
        ON CONFLICT (name) DO NOTHING
    """))

    # 3. Populate competitions from player_match_stats.competition
    conn.execute(text("""
        INSERT INTO competitions (name)
        SELECT DISTINCT competition FROM player_match_stats
        WHERE competition IS NOT NULL AND competition != ''
        ON CONFLICT (name) DO NOTHING
    """))

    # 4. Populate competitions from players.league (if not already present)
    conn.execute(text("""
        INSERT INTO competitions (name)
        SELECT DISTINCT league FROM players
        WHERE league IS NOT NULL AND league != ''
        AND league NOT IN (SELECT name FROM competitions)
        ON CONFLICT (name) DO NOTHING
    """))

    # 5. Update players.team_id from teams lookup
    conn.execute(text("""
        UPDATE players SET team_id = t.id
        FROM teams t
        WHERE players.current_club = t.name
        AND players.team_id IS NULL
    """))

    # 6. Create matches from distinct (external_match_id, match_date, competition) groups.
    # For each group, determine home/away teams from player_match_stats venue data.
    # First, create matches where we have external_match_id
    conn.execute(text("""
        INSERT INTO matches (external_id, competition_id, home_team_id, away_team_id, match_date, home_score, away_score)
        SELECT
            CAST(pms.external_match_id AS INTEGER),
            c.id,
            COALESCE(ht.id, 1),
            COALESCE(at.id, 1),
            pms.match_date,
            CASE WHEN pms.venue = 'HOME' THEN
                CAST(SPLIT_PART(pms.result, '-', 1) AS INTEGER)
            ELSE
                CAST(SPLIT_PART(pms.result, '-', 2) AS INTEGER)
            END,
            CASE WHEN pms.venue = 'HOME' THEN
                CAST(SPLIT_PART(pms.result, '-', 2) AS INTEGER)
            ELSE
                CAST(SPLIT_PART(pms.result, '-', 1) AS INTEGER)
            END
        FROM (
            SELECT DISTINCT ON (external_match_id)
                external_match_id, match_date, competition, venue, result,
                player_id
            FROM player_match_stats
            WHERE external_match_id IS NOT NULL
            AND external_match_id != ''
            ORDER BY external_match_id, id
        ) pms
        JOIN competitions c ON c.name = pms.competition
        LEFT JOIN players p ON p.id = pms.player_id
        LEFT JOIN teams ht ON ht.name = CASE WHEN pms.venue = 'HOME' THEN p.current_club ELSE pms.opponent END
        LEFT JOIN teams at ON at.name = CASE WHEN pms.venue = 'HOME' THEN pms.opponent ELSE p.current_club END
        WHERE NOT EXISTS (
            SELECT 1 FROM matches m WHERE m.external_id = CAST(pms.external_match_id AS INTEGER)
        )
    """))

    # 7. Update player_match_stats.match_id from matches lookup
    conn.execute(text("""
        UPDATE player_match_stats SET match_id = m.id
        FROM matches m
        WHERE CAST(player_match_stats.external_match_id AS INTEGER) = m.external_id
        AND player_match_stats.match_id IS NULL
        AND player_match_stats.external_match_id IS NOT NULL
        AND player_match_stats.external_match_id != ''
    """))


def downgrade() -> None:
    conn = op.get_bind()
    # Clear FK references
    conn.execute(text("UPDATE player_match_stats SET match_id = NULL"))
    conn.execute(text("UPDATE players SET team_id = NULL"))
    # Clear normalized data
    conn.execute(text("DELETE FROM matches"))
    conn.execute(text("DELETE FROM competitions"))
    conn.execute(text("DELETE FROM teams"))
