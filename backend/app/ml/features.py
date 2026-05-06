"""
Feature engineering for ML performance prediction.

Extracts training features from match_stats using a sliding window approach.
Reuses compute_per90, compute_rolling_averages, compute_form_index from
metrics_service for consistency with the existing metrics engine.
"""

import logging

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.services.metrics_service import (
    compute_form_index,
    compute_per90,
    compute_rolling_averages,
)
from app.services.position_baselines import POSITION_BASELINES

logger = logging.getLogger(__name__)

WINDOW_SIZE = settings.ML_WINDOW_SIZE
MIN_MATCHES = settings.ML_MIN_MATCHES

# 10 position keys for one-hot encoding
POSITION_KEYS = sorted(POSITION_BASELINES.keys())

# Per-90 stat names used as features
PER90_FEATURE_NAMES = [
    "goals", "assists", "xg", "xa", "shots", "shots_on_target",
    "key_passes", "crosses", "long_balls", "dribbles_completed",
    "tackles", "interceptions", "clearances", "blocks",
    "aerial_duels_won", "fouls_drawn", "fouls_committed", "passes_completed",
]

# Rolling average stat names
ROLLING_FEATURE_NAMES = [
    "goals", "assists", "xg", "xa", "shots", "key_passes",
    "tackles", "interceptions", "pass_accuracy", "rating", "minutes_played",
]

# Position alias resolution (same as position_baselines.py)
_ALIASES = {"LM": "LW", "RM": "RW", "CF": "ST"}


def _resolve_position(position: str) -> str:
    pos = _ALIASES.get(position, position)
    return pos if pos in POSITION_BASELINES else "CM"


def _compute_window_features(window: list[MatchStats], player: Player) -> dict:
    """
    Extract ML features from a window of matches.

    Returns dict with ~44 feature keys:
    - 18 per-90 stats
    - 11 rolling averages
    - 2 form features (score, trend_numeric)
    - 2 trend features (rating_slope, rating_std)
    - 1 has_xg_data boolean
    - 10 position one-hot
    - 1 age
    """
    features: dict[str, float] = {}

    # Per-90 stats from the window
    per90 = compute_per90(window)
    for name in PER90_FEATURE_NAMES:
        features[f"p90_{name}"] = getattr(per90, name, 0.0)

    # Rolling averages
    rolling = compute_rolling_averages(window, window=len(window))
    for name in ROLLING_FEATURE_NAMES:
        val = getattr(rolling, name, None)
        features[f"roll_{name}"] = float(val) if val is not None else 0.0

    # Form index
    form = compute_form_index(window, window=len(window), decay=0.85)
    features["form_score"] = form.score
    trend_map = {"rising": 1.0, "stable": 0.0, "declining": -1.0}
    features["form_trend_numeric"] = trend_map.get(form.trend, 0.0)

    # Rating trend features (slope and std from window ratings)
    ratings = [s.rating for s in window if s.rating and s.rating > 0]
    if len(ratings) >= 2:
        x = np.arange(len(ratings), dtype=float)
        coeffs = np.polyfit(x, ratings, 1)
        features["rating_slope"] = round(float(coeffs[0]), 4)
        features["rating_std"] = round(float(np.std(ratings)), 4)
    else:
        features["rating_slope"] = 0.0
        features["rating_std"] = 0.0

    # xG data availability
    has_xg = any(s.xg is not None and s.xg > 0 for s in window)
    features["has_xg_data"] = 1.0 if has_xg else 0.0

    # Player metadata
    features["age"] = float(player.age)

    # Position one-hot
    resolved_pos = _resolve_position(player.position)
    for pos_key in POSITION_KEYS:
        features[f"pos_{pos_key}"] = 1.0 if pos_key == resolved_pos else 0.0

    return features


def build_player_features(
    matches: list[MatchStats], player: Player
) -> pd.DataFrame:
    """
    Build feature matrix from a player's match history using sliding window.

    For each position i (where i >= WINDOW_SIZE), create a row:
      - Features: computed from matches[i-WINDOW_SIZE:i]
      - Target: rating of match[i]

    Matches must be sorted by match_date ascending.
    Returns DataFrame with feature columns + 'target_rating'.
    """
    rows = []
    for i in range(WINDOW_SIZE, len(matches)):
        target_match = matches[i]
        if not target_match.rating or target_match.rating <= 0:
            continue

        # Window is the WINDOW_SIZE matches before the target
        # Note: compute functions expect desc order (most recent first)
        window = list(reversed(matches[i - WINDOW_SIZE: i]))
        features = _compute_window_features(window, player)
        features["target_rating"] = target_match.rating
        rows.append(features)

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(rows)


def build_training_dataset(db: Session) -> tuple[pd.DataFrame, list[int]]:
    """
    Build combined training dataset across all eligible players.

    Returns (features_df, player_ids_used).
    Filters: exclude SEASON_SUMMARY, require rating > 0, require >= MIN_MATCHES.
    """
    # Get all players
    players = list(db.execute(select(Player)).scalars().all())
    all_frames = []
    player_ids_used = []

    for player in players:
        # Fetch matches sorted ascending by date
        matches = list(
            db.execute(
                select(MatchStats)
                .where(
                    MatchStats.player_id == player.id,
                    MatchStats.opponent != "SEASON_SUMMARY",
                    MatchStats.rating > 0,
                )
                .order_by(MatchStats.match_date.asc())
            ).scalars().all()
        )

        if len(matches) < MIN_MATCHES:
            continue

        df = build_player_features(matches, player)
        if df.empty:
            continue

        all_frames.append(df)
        player_ids_used.append(player.id)

    if not all_frames:
        return pd.DataFrame(), []

    combined = pd.concat(all_frames, ignore_index=True)
    # Fill any NaN with 0
    combined = combined.fillna(0.0)

    logger.info(
        "Training dataset: %d samples from %d players",
        len(combined),
        len(player_ids_used),
    )
    return combined, player_ids_used


def build_prediction_features(db: Session, player_id: int) -> dict | None:
    """
    Build feature vector for a single player using their most recent
    WINDOW_SIZE matches. Returns None if insufficient data.
    """
    player = db.execute(
        select(Player).where(Player.id == player_id)
    ).scalar_one_or_none()
    if not player:
        return None

    matches = list(
        db.execute(
            select(MatchStats)
            .where(
                MatchStats.player_id == player_id,
                MatchStats.opponent != "SEASON_SUMMARY",
                MatchStats.rating > 0,
            )
            .order_by(MatchStats.match_date.desc())
            .limit(WINDOW_SIZE)
        ).scalars().all()
    )

    if len(matches) < WINDOW_SIZE:
        return None

    # matches are desc order — compute functions expect desc (most recent first)
    features = _compute_window_features(matches, player)
    return features


def build_per90_matrix(db: Session) -> tuple[np.ndarray, list[int]]:
    """
    Build per-90 feature matrix for KMeans clustering.
    Returns (matrix, player_ids) where each row is a player's per-90 stats.
    Only includes players with >= MIN_MATCHES matches.
    """
    players = list(db.execute(select(Player)).scalars().all())
    rows = []
    player_ids = []

    for player in players:
        matches = list(
            db.execute(
                select(MatchStats)
                .where(
                    MatchStats.player_id == player.id,
                    MatchStats.opponent != "SEASON_SUMMARY",
                    MatchStats.minutes_played > 0,
                )
                .order_by(MatchStats.match_date.desc())
            ).scalars().all()
        )

        if len(matches) < MIN_MATCHES:
            continue

        per90 = compute_per90(matches)
        row = [getattr(per90, name, 0.0) for name in PER90_FEATURE_NAMES]
        rows.append(row)
        player_ids.append(player.id)

    if not rows:
        return np.array([]), []

    return np.array(rows), player_ids
