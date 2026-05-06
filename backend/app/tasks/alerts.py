"""
Celery tasks for breakout detection — triggered after ingestion or on-demand.
"""

import logging

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.services import alert_service

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.alerts.run_breakout_scan", queue="alerts")
def run_breakout_scan() -> dict:
    """Scan all tracked players for breakout alerts."""
    logger.info("Starting breakout detection scan")
    db = SessionLocal()
    try:
        return alert_service.run_full_scan(db)
    finally:
        db.close()
