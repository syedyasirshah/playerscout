"""
Model training, persistence, and loading for performance prediction.

Trains XGBoost and Linear Regression for rating prediction,
KMeans for player clustering. Models saved via joblib.
"""

import logging
import os

import joblib
import numpy as np
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(__file__), "trained_models")


def _ensure_model_dir() -> None:
    os.makedirs(MODEL_DIR, exist_ok=True)


def train_xgboost(X: np.ndarray, y: np.ndarray) -> tuple[XGBRegressor, float]:
    """
    Train XGBoost regressor with 5-fold cross-validation.
    Returns (fitted model, cv_mae).
    """
    model = XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        random_state=42,
        n_jobs=-1,
    )

    n_splits = min(5, max(2, len(y) // 5))
    cv_scores = cross_val_score(
        model, X, y, cv=n_splits, scoring="neg_mean_absolute_error"
    )
    cv_mae = float(-cv_scores.mean())

    model.fit(X, y)
    logger.info("XGBoost trained: CV MAE=%.4f", cv_mae)
    return model, cv_mae


def train_linear_regression(
    X: np.ndarray, y: np.ndarray
) -> tuple[LinearRegression, float]:
    """
    Train baseline linear regression with cross-validation.
    Returns (fitted model, cv_mae).
    """
    model = LinearRegression()

    n_splits = min(5, max(2, len(y) // 5))
    cv_scores = cross_val_score(
        model, X, y, cv=n_splits, scoring="neg_mean_absolute_error"
    )
    cv_mae = float(-cv_scores.mean())

    model.fit(X, y)
    logger.info("Linear Regression trained: CV MAE=%.4f", cv_mae)
    return model, cv_mae


def train_kmeans(
    X: np.ndarray, n_clusters: int = 8
) -> tuple[KMeans, StandardScaler]:
    """
    Train KMeans clustering on per-90 stats.
    Returns (fitted kmeans, fitted scaler).
    """
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Adjust clusters if fewer samples than requested clusters
    actual_clusters = min(n_clusters, len(X))
    model = KMeans(n_clusters=actual_clusters, random_state=42, n_init=10)
    model.fit(X_scaled)

    logger.info(
        "KMeans trained: %d clusters, inertia=%.2f",
        actual_clusters,
        model.inertia_,
    )
    return model, scaler


def save_models(
    xgb_model: XGBRegressor,
    lr_model: LinearRegression,
    kmeans_model: KMeans,
    kmeans_scaler: StandardScaler,
    feature_scaler: StandardScaler,
    xgb_mae: float,
    lr_mae: float,
) -> None:
    """Save all models and metadata to MODEL_DIR via joblib."""
    _ensure_model_dir()
    joblib.dump(xgb_model, os.path.join(MODEL_DIR, "xgboost_rating.joblib"))
    joblib.dump(lr_model, os.path.join(MODEL_DIR, "linear_rating.joblib"))
    joblib.dump(kmeans_model, os.path.join(MODEL_DIR, "kmeans_players.joblib"))
    joblib.dump(kmeans_scaler, os.path.join(MODEL_DIR, "kmeans_scaler.joblib"))
    joblib.dump(feature_scaler, os.path.join(MODEL_DIR, "feature_scaler.joblib"))
    joblib.dump(
        {"xgb_mae": xgb_mae, "lr_mae": lr_mae},
        os.path.join(MODEL_DIR, "metadata.joblib"),
    )
    logger.info("All models saved to %s", MODEL_DIR)


def load_models() -> dict:
    """
    Load all trained models.
    Returns dict with keys: xgboost, linear, kmeans, kmeans_scaler,
    feature_scaler, metadata.
    Raises FileNotFoundError if models not yet trained.
    """
    files = {
        "xgboost": "xgboost_rating.joblib",
        "linear": "linear_rating.joblib",
        "kmeans": "kmeans_players.joblib",
        "kmeans_scaler": "kmeans_scaler.joblib",
        "feature_scaler": "feature_scaler.joblib",
        "metadata": "metadata.joblib",
    }

    result = {}
    for key, filename in files.items():
        path = os.path.join(MODEL_DIR, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Model file {filename} not found. Train models first."
            )
        result[key] = joblib.load(path)

    return result
