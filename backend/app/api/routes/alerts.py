from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.config import settings
from app.core.database import get_db
from app.core.redis import cache_delete, cache_get, cache_set
from app.models.alert import Alert
from app.models.match_stats import MatchStats
from app.models.performance_prediction import PerformancePrediction
from app.models.player import Player
from app.schemas.alert import AlertListResponse, AlertResponse, AlertScanResponse
from app.services import alert_service

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=AlertListResponse)
def list_alerts(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    unread_only: bool = False,
    severity: str | None = None,
    alert_type: str | None = None,
    player_id: int | None = None,
    db: Session = Depends(get_db),
):
    """List alerts with pagination and filtering."""
    items, total = alert_service.get_alerts(
        db, page=page, size=size, unread_only=unread_only,
        severity=severity, alert_type=alert_type, player_id=player_id,
    )
    info = paginate_info(total, page, size)
    return AlertListResponse(
        items=[AlertResponse(**item) for item in items],
        **info,
    )


@router.get("/alerts/recent", response_model=list[AlertResponse])
def get_recent_alerts(db: Session = Depends(get_db)):
    """Get up to 10 most recent unread alerts (cached in Redis)."""
    items = alert_service.get_recent_unread_cached(db)
    return [AlertResponse(**item) for item in items]


@router.get("/alerts/unread-count")
def get_unread_count(db: Session = Depends(get_db)):
    """Get count of unread alerts."""
    return {"count": alert_service.get_unread_count(db)}


@router.post("/alerts/{alert_id}/read", response_model=AlertResponse)
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    """Mark an alert as read."""
    result = alert_service.mark_alert_read(db, alert_id)
    if not result:
        raise HTTPException(status_code=404, detail="Alert not found")
    return AlertResponse(**result)


@router.post("/alerts/scan", response_model=AlertScanResponse)
def trigger_scan():
    """Trigger an async breakout detection scan."""
    from app.tasks.alerts import run_breakout_scan

    task = run_breakout_scan.delay()
    return AlertScanResponse(task_id=task.id, status="queued")


DASHBOARD_STATS_KEY = "dashboard:stats"


@router.get("/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Dashboard stats: tracked players, unread alerts, matches analyzed (cached)."""
    cached = cache_get(DASHBOARD_STATS_KEY)
    if cached:
        return cached

    tracked = db.query(func.count(Player.id)).filter(Player.is_tracked == True).scalar() or 0  # noqa: E712
    unread = alert_service.get_unread_count(db)
    matches = db.query(func.count(MatchStats.id)).filter(
        MatchStats.opponent != "SEASON_SUMMARY"
    ).scalar() or 0

    result = {
        "total_tracked_players": tracked,
        "breakout_alerts": unread,
        "matches_analyzed": matches,
        "avg_prediction_accuracy": round(
            db.query(func.avg(PerformancePrediction.confidence)).scalar() or 0.0, 4
        ),
    }

    try:
        cache_set(DASHBOARD_STATS_KEY, result, ttl=settings.CACHE_TTL_DASHBOARD)
    except Exception:
        pass

    return result
