"""
Celery tasks for ML training and batch prediction.
Routed to the 'ml' queue via celery_app task_routes.
"""

import logging

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.services import prediction_service

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.ml.train_models", queue="ml")
def train_models_task() -> dict:
    """Train all ML models (XGBoost, Linear Regression, KMeans)."""
    logger.info("Starting ML model training")
    db = SessionLocal()
    try:
        return prediction_service.train_models(db)
    finally:
        db.close()


@celery_app.task(name="app.tasks.ml.run_batch_predictions", queue="ml")
def run_batch_predictions_task() -> dict:
    """Run predictions for all eligible tracked players."""
    logger.info("Starting batch predictions")
    db = SessionLocal()
    try:
        return prediction_service.run_batch_predictions(db)
    finally:
        db.close()


@celery_app.task(name="app.tasks.ml.train_and_predict", queue="ml")
def train_and_predict_task() -> dict:
    """Train models then run batch predictions."""
    logger.info("Starting train + predict pipeline")
    db = SessionLocal()
    try:
        train_result = prediction_service.train_models(db)
        predict_result = prediction_service.run_batch_predictions(db)
        return {"training": train_result, "predictions": predict_result}
    finally:
        db.close()
