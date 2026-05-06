"""
Celery tasks for pre-warming player dashboard caches.
"""

import logging

from app.core.celery_app import celery_app
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.dashboard.precompute_dashboards", queue="ml")
def precompute_dashboards() -> dict:
    """Pre-warm dashboard cache for all tracked players."""
    from app.models.player import Player
    from app.services.player_dashboard_service import get_player_dashboard

    db = SessionLocal()
    try:
        players = (
            db.query(Player)
            .filter(Player.is_tracked == True)  # noqa: E712
            .all()
        )
        warmed = 0
        for player in players:
            try:
                get_player_dashboard(db, player.id)
                warmed += 1
            except Exception:
                logger.exception("Failed to pre-warm dashboard for player %d", player.id)

        logger.info("Pre-warmed dashboards for %d players", warmed)
        return {"players_warmed": warmed}
    finally:
        db.close()
