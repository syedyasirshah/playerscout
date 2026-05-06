"""
Prediction pipeline — generates performance predictions and finds similar players.
"""

import json
import logging

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.ml.features import (
    PER90_FEATURE_NAMES,
    build_per90_matrix,
    build_prediction_features,
)
from app.ml.models import load_models
from app.models.match_stats import MatchStats
from app.models.performance_prediction import PerformancePrediction
from app.models.player import Player

logger = logging.getLogger(__name__)

MIN_MATCHES = settings.ML_MIN_MATCHES
SIMILAR_COUNT = settings.ML_SIMILAR_PLAYERS_COUNT


def _classify_trend(predicted_rating: float, recent_ratings: list[float]) -> str:
    """
    Compare predicted average vs recent average.
    Threshold ±0.3 matches existing form trend detection.
    """
    if not recent_ratings:
        return "Stable"
    recent_avg = sum(recent_ratings) / len(recent_ratings)
    diff = predicted_rating - recent_avg
    if diff > 0.3:
        return "Rising"
    elif diff < -0.3:
        return "Declining"
    return "Stable"


def _compute_confidence(cv_mae: float) -> float:
    """
    Confidence based on cross-validation MAE.
    Lower MAE = higher confidence. Clipped to [0.1, 0.95].
    """
    # Rating scale is 0-10, MAE of 0 = perfect, MAE of 2+ = very poor
    raw = 1.0 - (cv_mae / 2.0)
    return round(max(0.1, min(0.95, raw)), 2)


def predict_player_rating(player_id: int, db: Session) -> dict | None:
    """
    Generate performance prediction for a single player.
    Returns dict with prediction data or None if insufficient data.
    """
    features = build_prediction_features(db, player_id)
    if features is None:
        return None

    try:
        models = load_models()
    except FileNotFoundError:
        logger.warning("Models not trained yet, cannot predict")
        return None

    metadata = models["metadata"]
    scaler = models["feature_scaler"]

    # Build feature array in consistent column order
    feature_names = sorted(features.keys())
    feature_values = np.array([[features[k] for k in feature_names]])

    # Scale features
    feature_scaled = scaler.transform(feature_values)

    # Predict with both models
    xgb_pred = float(models["xgboost"].predict(feature_scaled)[0])
    lr_pred = float(models["linear"].predict(feature_scaled)[0])

    # Clamp predictions to valid rating range
    xgb_pred = max(0.0, min(10.0, xgb_pred))
    lr_pred = max(0.0, min(10.0, lr_pred))

    # Pick model with lower CV MAE
    xgb_mae = metadata["xgb_mae"]
    lr_mae = metadata["lr_mae"]
    if xgb_mae <= lr_mae:
        predicted_rating = round(xgb_pred, 2)
        model_used = "xgboost"
        cv_mae = xgb_mae
    else:
        predicted_rating = round(lr_pred, 2)
        model_used = "linear_regression"
        cv_mae = lr_mae

    # Confidence interval
    margin = cv_mae * 1.5
    predicted_low = round(max(0.0, predicted_rating - margin), 2)
    predicted_high = round(min(10.0, predicted_rating + margin), 2)

    # Trend classification using recent match ratings
    recent_matches = list(
        db.execute(
            select(MatchStats)
            .where(
                MatchStats.player_id == player_id,
                MatchStats.opponent != "SEASON_SUMMARY",
                MatchStats.rating > 0,
            )
            .order_by(MatchStats.match_date.desc())
            .limit(5)
        ).scalars().all()
    )
    recent_ratings = [m.rating for m in recent_matches if m.rating and m.rating > 0]
    trend = _classify_trend(predicted_rating, recent_ratings)

    # KMeans cluster + similar players
    cluster_id = None
    similar_player_ids: list[int] = []
    try:
        player = db.execute(
            select(Player).where(Player.id == player_id)
        ).scalar_one_or_none()
        if player:
            from app.services.metrics_service import compute_per90

            player_matches = list(
                db.execute(
                    select(MatchStats)
                    .where(
                        MatchStats.player_id == player_id,
                        MatchStats.opponent != "SEASON_SUMMARY",
                        MatchStats.minutes_played > 0,
                    )
                    .order_by(MatchStats.match_date.desc())
                ).scalars().all()
            )
            if len(player_matches) >= MIN_MATCHES:
                per90 = compute_per90(player_matches)
                per90_vec = np.array(
                    [[getattr(per90, n, 0.0) for n in PER90_FEATURE_NAMES]]
                )
                km_scaler = models["kmeans_scaler"]
                per90_scaled = km_scaler.transform(per90_vec)
                cluster_id = int(models["kmeans"].predict(per90_scaled)[0])
                similar_player_ids = _find_similar_ids(
                    player_id, per90_scaled[0], cluster_id, db, models
                )
    except Exception:
        logger.warning("Failed to compute cluster for player %s", player_id, exc_info=True)

    confidence = _compute_confidence(cv_mae)

    return {
        "player_id": player_id,
        "predicted_rating": predicted_rating,
        "predicted_rating_low": predicted_low,
        "predicted_rating_high": predicted_high,
        "trend": trend,
        "confidence": confidence,
        "model_used": model_used,
        "features_used": len(recent_matches),
        "cluster_id": cluster_id,
        "similar_player_ids": similar_player_ids,
    }


def _find_similar_ids(
    player_id: int,
    player_scaled: np.ndarray,
    cluster_id: int,
    db: Session,
    models: dict,
) -> list[int]:
    """Find similar player IDs in the same cluster by Euclidean distance."""
    per90_matrix, all_player_ids = build_per90_matrix(db)
    if len(per90_matrix) == 0:
        return []

    km_scaler = models["kmeans_scaler"]
    all_scaled = km_scaler.transform(per90_matrix)
    all_clusters = models["kmeans"].predict(all_scaled)

    # Filter to same cluster, exclude self
    candidates = []
    for i, pid in enumerate(all_player_ids):
        if pid == player_id:
            continue
        if all_clusters[i] == cluster_id:
            dist = float(np.linalg.norm(player_scaled - all_scaled[i]))
            candidates.append((pid, dist))

    candidates.sort(key=lambda x: x[1])
    return [pid for pid, _ in candidates[:SIMILAR_COUNT]]


def find_similar_players(
    player_id: int, db: Session, top_n: int = 5
) -> list[dict]:
    """
    Find similar players with full details.
    Returns list of {id, name, position, current_club, similarity_score}.
    """
    try:
        models = load_models()
    except FileNotFoundError:
        return []

    from app.services.metrics_service import compute_per90

    player = db.execute(
        select(Player).where(Player.id == player_id)
    ).scalar_one_or_none()
    if not player:
        return []

    matches = list(
        db.execute(
            select(MatchStats)
            .where(
                MatchStats.player_id == player_id,
                MatchStats.opponent != "SEASON_SUMMARY",
                MatchStats.minutes_played > 0,
            )
            .order_by(MatchStats.match_date.desc())
        ).scalars().all()
    )
    if len(matches) < MIN_MATCHES:
        return []

    per90 = compute_per90(matches)
    per90_vec = np.array([[getattr(per90, n, 0.0) for n in PER90_FEATURE_NAMES]])
    km_scaler = models["kmeans_scaler"]
    per90_scaled = km_scaler.transform(per90_vec)
    cluster_id = int(models["kmeans"].predict(per90_scaled)[0])

    # Get all players' per90 data
    per90_matrix, all_player_ids = build_per90_matrix(db)
    if len(per90_matrix) == 0:
        return []

    all_scaled = km_scaler.transform(per90_matrix)
    all_clusters = models["kmeans"].predict(all_scaled)

    candidates = []
    for i, pid in enumerate(all_player_ids):
        if pid == player_id:
            continue
        if all_clusters[i] == cluster_id:
            dist = float(np.linalg.norm(per90_scaled[0] - all_scaled[i]))
            candidates.append((pid, dist))

    candidates.sort(key=lambda x: x[1])
    top = candidates[:top_n]

    # Hydrate with player info
    if not top:
        return []

    max_dist = max(d for _, d in top) if top else 1.0
    result = []
    for pid, dist in top:
        p = db.execute(select(Player).where(Player.id == pid)).scalar_one_or_none()
        if p:
            similarity = round(1.0 - (dist / max_dist) if max_dist > 0 else 1.0, 2)
            result.append({
                "id": p.id,
                "name": p.name,
                "position": p.position,
                "current_club": p.current_club,
                "similarity_score": max(0.1, similarity),
            })

    return result


def predict_batch(db: Session) -> dict:
    """
    Run predictions for all eligible tracked players.
    Stores results in performance_predictions table.
    """
    players = list(
        db.execute(
            select(Player).where(Player.is_tracked == True)  # noqa: E712
        ).scalars().all()
    )

    predictions_made = 0
    skipped = 0
    errors = 0

    for player in players:
        try:
            result = predict_player_rating(player.id, db)
            if result is None:
                skipped += 1
                continue

            pred = PerformancePrediction(
                player_id=result["player_id"],
                predicted_rating=result["predicted_rating"],
                predicted_rating_low=result["predicted_rating_low"],
                predicted_rating_high=result["predicted_rating_high"],
                trend=result["trend"],
                confidence=result["confidence"],
                model_used=result["model_used"],
                features_used=result["features_used"],
                cluster_id=result["cluster_id"],
                similar_player_ids=json.dumps(result["similar_player_ids"]),
            )
            db.add(pred)
            predictions_made += 1
        except Exception:
            logger.warning(
                "Failed to predict for player %s", player.id, exc_info=True
            )
            errors += 1

    db.commit()
    logger.info(
        "Batch prediction: %d made, %d skipped, %d errors",
        predictions_made, skipped, errors,
    )
    return {
        "predictions_made": predictions_made,
        "skipped": skipped,
        "errors": errors,
    }
