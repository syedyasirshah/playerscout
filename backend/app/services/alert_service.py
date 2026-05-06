"""
Alert service — CRUD operations and rule-based breakout detection engine.

Detection runs after ingestion or on-demand, scanning all tracked players
for breakout form, form drops, metric spikes, and top-percentile performance.
"""

import logging
import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.redis import cache_delete, cache_get, cache_set
from app.models.alert import Alert
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.services.metrics_service import (
    compute_form_index,
    compute_per90,
    compute_position_normalized,
)
from app.services.player_service import get_players

logger = logging.getLogger(__name__)

DEDUP_DAYS = 7
RECENT_ALERTS_KEY = "alerts:recent"
RECENT_ALERTS_TTL = 600  # 10 minutes

# Readable labels for stats in spike messages
STAT_LABELS = {
    "goals": "Goals",
    "assists": "Assists",
    "xg": "xG",
    "xa": "xA",
    "shots": "Shots",
    "shots_on_target": "Shots on Target",
    "key_passes": "Key Passes",
    "dribbles_completed": "Dribbles",
    "tackles": "Tackles",
    "interceptions": "Interceptions",
    "clearances": "Clearances",
    "aerial_duels_won": "Aerial Duels Won",
    "passes_completed": "Passes Completed",
}


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------

def get_alerts(
    db: Session,
    page: int = 1,
    size: int = 20,
    unread_only: bool = False,
    severity: str | None = None,
    alert_type: str | None = None,
    player_id: int | None = None,
) -> tuple[list[dict], int]:
    """Return paginated alerts with player_name from JOIN."""
    query = (
        db.query(Alert, Player.name)
        .join(Player, Alert.player_id == Player.id)
    )
    if unread_only:
        query = query.filter(Alert.is_read == False)  # noqa: E712
    if severity:
        query = query.filter(Alert.severity == severity)
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if player_id is not None:
        query = query.filter(Alert.player_id == player_id)

    total = query.count()
    items = (
        query.order_by(Alert.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    results = []
    for alert, player_name in items:
        results.append({
            "id": alert.id,
            "player_id": alert.player_id,
            "player_name": player_name,
            "alert_type": alert.alert_type,
            "message": alert.message,
            "severity": alert.severity,
            "is_read": alert.is_read,
            "created_at": alert.created_at,
        })
    return results, total


def mark_alert_read(db: Session, alert_id: int) -> dict | None:
    """Mark an alert as read and return it with player_name."""
    row = (
        db.query(Alert, Player.name)
        .join(Player, Alert.player_id == Player.id)
        .filter(Alert.id == alert_id)
        .first()
    )
    if not row:
        return None

    alert, player_name = row
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    invalidate_alerts_cache()

    return {
        "id": alert.id,
        "player_id": alert.player_id,
        "player_name": player_name,
        "alert_type": alert.alert_type,
        "message": alert.message,
        "severity": alert.severity,
        "is_read": alert.is_read,
        "created_at": alert.created_at,
    }


def get_unread_count(db: Session) -> int:
    return db.query(func.count(Alert.id)).filter(Alert.is_read == False).scalar() or 0  # noqa: E712


def get_recent_unread_cached(db: Session) -> list[dict]:
    """Return up to 10 recent unread alerts, with Redis caching."""
    cached = cache_get(RECENT_ALERTS_KEY)
    if cached is not None:
        return cached

    items, _ = get_alerts(db, page=1, size=10, unread_only=True)
    try:
        cache_set(RECENT_ALERTS_KEY, items, ttl=RECENT_ALERTS_TTL)
    except Exception:
        logger.warning("Failed to cache recent alerts")
    return items


def invalidate_alerts_cache() -> None:
    cache_delete(RECENT_ALERTS_KEY)
    cache_delete("dashboard:stats")


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def _has_recent_duplicate(
    db: Session, player_id: int, alert_type: str, days: int = DEDUP_DAYS,
) -> bool:
    """Check if a similar alert already exists within the dedup window."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    return db.query(
        db.query(Alert)
        .filter(
            Alert.player_id == player_id,
            Alert.alert_type == alert_type,
            Alert.created_at >= cutoff,
        )
        .exists()
    ).scalar()


def _create_alert(
    db: Session,
    player_id: int,
    alert_type: str,
    message: str,
    severity: str,
) -> Alert | None:
    """Create an alert if no recent duplicate exists."""
    if _has_recent_duplicate(db, player_id, alert_type):
        return None

    alert = Alert(
        player_id=player_id,
        alert_type=alert_type,
        message=message,
        severity=severity,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    invalidate_alerts_cache()
    return alert


# ---------------------------------------------------------------------------
# Detection rules
# ---------------------------------------------------------------------------

def detect_breakout(
    db: Session,
    player_id: int,
    stats: list[MatchStats],
    form: object,
) -> Alert | None:
    """
    Breakout: 3+ consecutive recent matches with rating >= 7.5,
    OR form index >= 8.0 with rising trend.
    """
    # Check consecutive high ratings (stats are sorted DESC — most recent first)
    recent = stats[:3]
    if len(recent) >= 3 and all(
        s.rating and s.rating >= 7.5 for s in recent
    ):
        ratings = ", ".join(f"{s.rating:.1f}" for s in recent)
        return _create_alert(
            db, player_id, "breakout",
            f"3 consecutive matches with rating above 7.5 ({ratings}) — breakout form detected.",
            "high",
        )

    # Check form index
    if hasattr(form, "score") and hasattr(form, "trend"):
        if form.score >= 8.0 and form.trend == "rising":
            return _create_alert(
                db, player_id, "breakout",
                f"Form index {form.score:.2f} with rising trend — breakout form detected.",
                "high",
            )

    return None


def detect_form_drop(
    db: Session,
    player_id: int,
    stats: list[MatchStats],
    form: object,
) -> Alert | None:
    """
    Form drop: 3+ consecutive recent matches with rating < 6.0,
    OR form index declining with score < 5.5.
    """
    recent = stats[:3]
    if len(recent) >= 3 and all(
        s.rating and 0 < s.rating < 6.0 for s in recent
    ):
        ratings = ", ".join(f"{s.rating:.1f}" for s in recent)
        return _create_alert(
            db, player_id, "form_drop",
            f"3 consecutive matches with rating below 6.0 ({ratings}) — form decline detected.",
            "medium",
        )

    if hasattr(form, "score") and hasattr(form, "trend"):
        if form.trend == "declining" and form.score < 5.5 and form.score > 0:
            return _create_alert(
                db, player_id, "form_drop",
                f"Form index {form.score:.2f} with declining trend — form decline detected.",
                "medium",
            )

    return None


def detect_metric_spike(
    db: Session,
    player_id: int,
    pos_normalized: object,
) -> Alert | None:
    """
    Metric spike: any per-90 stat exceeds 2x the position baseline.
    """
    if not hasattr(pos_normalized, "stats") or not pos_normalized.stats:
        return None

    spikes = []
    for stat_name, value in pos_normalized.stats.items():
        if value > 2.0:
            label = STAT_LABELS.get(stat_name, stat_name)
            spikes.append(f"{label} ({value:.1f}x)")

    if not spikes:
        return None

    spike_list = ", ".join(spikes[:3])  # limit to top 3 in message
    return _create_alert(
        db, player_id, "metric_spike",
        f"Per-90 stats exceed 2x position average: {spike_list} — metric spike detected.",
        "medium",
    )


def detect_top_form(
    db: Session,
    all_form_scores: list[tuple[int, str, float]],
) -> list[Alert]:
    """
    Top form: players whose form index is in the top 5% among all tracked players.
    all_form_scores: list of (player_id, player_name, form_score)
    """
    if len(all_form_scores) < 5:
        # Too few players for meaningful percentile
        return []

    scores = sorted([s for _, _, s in all_form_scores if s > 0], reverse=True)
    if not scores:
        return []

    # 95th percentile index (top 5%)
    idx = max(0, math.ceil(len(scores) * 0.05) - 1)
    threshold = scores[idx]

    alerts = []
    for player_id, player_name, score in all_form_scores:
        if score >= threshold and score > 0:
            alert = _create_alert(
                db, player_id, "top_form",
                f"{player_name} is in top 5% form among tracked players (form index: {score:.2f}).",
                "high",
            )
            if alert:
                alerts.append(alert)
    return alerts


# ---------------------------------------------------------------------------
# Orchestrator — full scan across all tracked players
# ---------------------------------------------------------------------------

def run_full_scan(db: Session) -> dict:
    """
    Scan all tracked players for breakout alerts.
    Reuses compute functions from metrics_service directly.
    """
    players, total = get_players(db, tracked_only=True, size=9999)
    alerts_created = 0
    all_form_scores: list[tuple[int, str, float]] = []

    # Batch fetch all match stats for all tracked players (avoids N+1)
    tracked_ids = [p.id for p in players]
    all_stats_rows = list(
        db.execute(
            select(MatchStats)
            .where(
                MatchStats.player_id.in_(tracked_ids),
                MatchStats.opponent != "SEASON_SUMMARY",
            )
            .order_by(MatchStats.player_id, MatchStats.match_date.desc())
        ).scalars().all()
    ) if tracked_ids else []

    # Group by player_id
    from collections import defaultdict
    stats_by_player: dict[int, list[MatchStats]] = defaultdict(list)
    for stat in all_stats_rows:
        stats_by_player[stat.player_id].append(stat)

    for player in players:
        stats = stats_by_player.get(player.id, [])
        if not stats:
            continue

        # Compute metrics using existing pure functions
        form = compute_form_index(stats, window=5, decay=0.85)
        per90 = compute_per90(stats)
        pos_norm = compute_position_normalized(per90, player.position)

        # Collect form scores for top-5% detection later
        if form.score > 0:
            all_form_scores.append((player.id, player.name, form.score))

        # Run per-player detectors
        if detect_breakout(db, player.id, stats, form):
            alerts_created += 1
        if detect_form_drop(db, player.id, stats, form):
            alerts_created += 1
        if detect_metric_spike(db, player.id, pos_norm):
            alerts_created += 1

    # Run cross-player detector
    top_alerts = detect_top_form(db, all_form_scores)
    alerts_created += len(top_alerts)

    # Invalidate cache once after all alerts created
    invalidate_alerts_cache()

    logger.info(
        "Breakout scan complete: %d players scanned, %d alerts created",
        total, alerts_created,
    )
    return {"players_scanned": total, "alerts_created": alerts_created}
