"""
Prediction service — orchestrates ML training, prediction, and storage.
"""

import json
import logging
import math
from datetime import datetime

import numpy as np
from sklearn.preprocessing import StandardScaler
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.ml.features import build_per90_matrix, build_training_dataset
from app.ml.models import (
    load_models,
    save_models,
    train_kmeans,
    train_linear_regression,
    train_xgboost,
)
from app.ml.predictor import find_similar_players, predict_batch, predict_player_rating
from app.models.performance_prediction import PerformancePrediction
from app.models.player import Player

logger = logging.getLogger(__name__)

CACHE_TTL = settings.ML_PREDICTION_CACHE_TTL


def train_models(db: Session) -> dict:
    """
    Full training pipeline:
    1. Build training dataset
    2. Train XGBoost + Linear Regression
    3. Train KMeans clustering
    4. Save all models
    Returns training metrics.
    """
    # Build training data
    dataset, player_ids = build_training_dataset(db)
    if dataset.empty:
        return {
            "error": "No training data available. Need players with >= "
            f"{settings.ML_MIN_MATCHES} matches with ratings.",
            "players_trained_on": 0,
            "training_samples": 0,
        }

    # Split features and target
    target_col = "target_rating"
    feature_cols = [c for c in dataset.columns if c != target_col]
    X = dataset[feature_cols].values
    y = dataset[target_col].values

    # Scale features
    feature_scaler = StandardScaler()
    X_scaled = feature_scaler.fit_transform(X)

    # Train regression models
    xgb_model, xgb_mae = train_xgboost(X_scaled, y)
    lr_model, lr_mae = train_linear_regression(X_scaled, y)

    # Train KMeans on per-90 data
    per90_matrix, per90_player_ids = build_per90_matrix(db)
    clusters_created = 0
    if len(per90_matrix) > 0:
        kmeans_model, kmeans_scaler = train_kmeans(
            per90_matrix, n_clusters=settings.ML_KMEANS_CLUSTERS
        )
        clusters_created = kmeans_model.n_clusters
    else:
        # Dummy models if no per90 data
        kmeans_model = train_kmeans(np.zeros((2, len(feature_cols))), n_clusters=2)[0]
        kmeans_scaler = StandardScaler().fit(np.zeros((2, len(feature_cols))))

    # Save all models
    save_models(
        xgb_model, lr_model, kmeans_model, kmeans_scaler, feature_scaler,
        xgb_mae, lr_mae,
    )

    result = {
        "xgboost_mae": round(xgb_mae, 4),
        "linear_mae": round(lr_mae, 4),
        "players_trained_on": len(player_ids),
        "training_samples": len(dataset),
        "clusters_created": clusters_created,
        "trained_at": datetime.utcnow().isoformat(),
    }
    logger.info("Training complete: %s", result)
    return result


def get_prediction(db: Session, player_id: int) -> dict | None:
    """
    Get latest prediction for a player (Redis cached).
    """
    cache_key = f"prediction:{player_id}"
    cached = cache_get(cache_key)
    if cached:
        return cached

    # Check DB for most recent prediction
    pred = db.execute(
        select(PerformancePrediction)
        .where(PerformancePrediction.player_id == player_id)
        .order_by(PerformancePrediction.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if not pred:
        return None

    player = db.execute(
        select(Player).where(Player.id == player_id)
    ).scalar_one_or_none()
    if not player:
        return None

    # Parse similar player IDs and hydrate (batch query instead of N+1)
    similar_ids = json.loads(pred.similar_player_ids) if pred.similar_player_ids else []
    similar_players = []
    if similar_ids:
        similar_db = db.execute(
            select(Player).where(Player.id.in_(similar_ids))
        ).scalars().all()
        player_map = {p.id: p for p in similar_db}
        for sid in similar_ids:
            sp = player_map.get(sid)
            if sp:
                similar_players.append({
                    "id": sp.id,
                    "name": sp.name,
                    "position": sp.position,
                    "current_club": sp.team.name if sp.team else sp.current_club,
                    "similarity_score": 0.8,
                })

    result = {
        "player_id": pred.player_id,
        "player_name": player.name,
        "predicted_rating": pred.predicted_rating,
        "predicted_rating_low": pred.predicted_rating_low,
        "predicted_rating_high": pred.predicted_rating_high,
        "trend": pred.trend,
        "confidence": pred.confidence,
        "model_used": pred.model_used,
        "similar_players": similar_players,
        "matches_analyzed": pred.features_used,
        "created_at": pred.created_at.isoformat() if pred.created_at else None,
    }

    try:
        cache_set(cache_key, result, ttl=CACHE_TTL)
    except Exception:
        logger.warning("Failed to cache prediction for player %s", player_id)

    return result


def run_batch_predictions(db: Session) -> dict:
    """
    Run predictions for all tracked players with sufficient data.
    Invalidates caches after.
    """
    result = predict_batch(db)

    # Invalidate prediction caches
    cache_delete_pattern("prediction:*")
    cache_delete_pattern("predictions:list:*")

    return result


def get_predictions_list(
    db: Session,
    page: int = 1,
    size: int = 20,
    position: str | None = None,
    trend: str | None = None,
    min_confidence: float | None = None,
) -> tuple[list[dict], int]:
    """
    Get paginated list of latest predictions for all players (cached).
    Uses a subquery to get the most recent prediction per player.
    """
    cache_key = f"predictions:list:{page}:{size}:{position or 'all'}:{trend or 'all'}:{min_confidence or 'none'}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached["items"], cached["total"]

    # Subquery: max created_at per player
    latest_sub = (
        select(
            PerformancePrediction.player_id,
            func.max(PerformancePrediction.created_at).label("max_created"),
        )
        .group_by(PerformancePrediction.player_id)
        .subquery()
    )

    # Main query joining with latest
    query = (
        select(PerformancePrediction, Player)
        .join(Player, PerformancePrediction.player_id == Player.id)
        .join(
            latest_sub,
            (PerformancePrediction.player_id == latest_sub.c.player_id)
            & (PerformancePrediction.created_at == latest_sub.c.max_created),
        )
    )

    # Apply filters
    if position:
        query = query.where(Player.position == position)
    if trend:
        query = query.where(PerformancePrediction.trend == trend)
    if min_confidence is not None:
        query = query.where(PerformancePrediction.confidence >= min_confidence)

    query = query.order_by(PerformancePrediction.predicted_rating.desc())

    # Count total (with filters applied)
    count_sub = query.subquery()
    total = db.execute(select(func.count()).select_from(count_sub)).scalar() or 0

    # Paginate
    offset = (page - 1) * size
    results = db.execute(query.offset(offset).limit(size)).all()

    items = []
    for pred, player in results:
        items.append({
            "player_id": pred.player_id,
            "player_name": player.name,
            "position": player.position,
            "current_club": player.team.name if player.team else player.current_club,
            "predicted_rating": pred.predicted_rating,
            "trend": pred.trend,
            "confidence": pred.confidence,
            "created_at": pred.created_at.isoformat() if pred.created_at else None,
        })

    try:
        cache_set(cache_key, {"items": items, "total": total}, ttl=settings.CACHE_TTL)
    except Exception:
        logger.warning("Failed to cache predictions list")

    return items, total


def get_similar_players_for(db: Session, player_id: int) -> list[dict]:
    """Get similar players for a given player using KMeans clustering."""
    return find_similar_players(player_id, db, top_n=settings.ML_SIMILAR_PLAYERS_COUNT)
