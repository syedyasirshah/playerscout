"""
Celery tasks for data ingestion — scheduled and on-demand.
"""

import logging

from app.core.celery_app import celery_app
from app.core.config import settings
from app.services import ingestion_service

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.ingestion.ingest_competition", queue="ingestion")
def ingest_competition(competition_code: str) -> dict:
    """Ingest matches + scorers for a single competition."""
    logger.info("Starting ingestion for competition %s", competition_code)
    result = ingestion_service.ingest_full_competition(competition_code)
    from app.tasks.alerts import run_breakout_scan
    from app.tasks.dashboard import precompute_dashboards
    from app.tasks.metrics import refresh_aggregated_metrics
    run_breakout_scan.delay()
    refresh_aggregated_metrics.delay()
    precompute_dashboards.delay()
    return result


@celery_app.task(name="app.tasks.ingestion.ingest_all_competitions", queue="ingestion")
def ingest_all_competitions() -> dict:
    """Ingest all configured default competitions."""
    results = {}
    for code in settings.INGESTION_DEFAULT_COMPETITIONS:
        logger.info("Ingesting competition %s", code)
        results[code] = ingestion_service.ingest_full_competition(code)
    from app.tasks.alerts import run_breakout_scan
    from app.tasks.dashboard import precompute_dashboards
    from app.tasks.metrics import refresh_aggregated_metrics
    run_breakout_scan.delay()
    refresh_aggregated_metrics.delay()
    precompute_dashboards.delay()
    return results


@celery_app.task(name="app.tasks.ingestion.ingest_matches", queue="ingestion")
def ingest_matches_task(
    competition_code: str,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    """Ingest only matches for a competition."""
    from datetime import date
    df = date.fromisoformat(date_from) if date_from else None
    dt = date.fromisoformat(date_to) if date_to else None
    return ingestion_service.ingest_matches(competition_code, date_from=df, date_to=dt)


@celery_app.task(name="app.tasks.ingestion.ingest_scorers", queue="ingestion")
def ingest_scorers_task(competition_code: str, season: int | None = None) -> dict:
    """Ingest top scorers for a competition."""
    return ingestion_service.ingest_scorers(competition_code, season=season)


@celery_app.task(name="app.tasks.ingestion.ingest_team_squad", queue="ingestion")
def ingest_team_squad_task(team_id: int) -> dict:
    """Ingest a team's full squad."""
    return ingestion_service.ingest_team_squad(team_id)


# --- Celery Beat schedule (periodic tasks) ---
celery_app.conf.beat_schedule = {
    "ingest-all-competitions-daily": {
        "task": "app.tasks.ingestion.ingest_all_competitions",
        "schedule": 86400.0,  # every 24 hours
    },
}
