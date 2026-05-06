"""
Celery tasks for refreshing aggregated metrics.
Routed to the 'ml' queue via celery_app task_routes.
"""

import logging

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.services import aggregated_metrics_service

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.metrics.refresh_aggregated_metrics", queue="ml")
def refresh_aggregated_metrics() -> dict:
    """Refresh aggregated metrics for all tracked players."""
    logger.info("Starting aggregated metrics refresh")
    db = SessionLocal()
    try:
        return aggregated_metrics_service.refresh_all_tracked(db)
    finally:
        db.close()


@celery_app.task(name="app.tasks.metrics.refresh_player_aggregated_metrics", queue="ml")
def refresh_player_aggregated_metrics(player_id: int) -> dict:
    """Refresh aggregated metrics for a single player."""
    logger.info("Refreshing aggregated metrics for player %d", player_id)
    db = SessionLocal()
    try:
        aggregated_metrics_service.refresh_player_metrics(db, player_id)
        db.commit()
        return {"player_id": player_id, "status": "refreshed"}
    finally:
        db.close()
