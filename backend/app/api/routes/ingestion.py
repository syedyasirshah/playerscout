from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.utils import paginate_info
from app.schemas.ingestion import (
    IngestionLogListResponse,
    IngestionLogResponse,
    IngestionTrigger,
    TaskStatusResponse,
    TeamSquadTrigger,
)
from app.services.ingestion_service import get_ingestion_logs
from app.tasks.ingestion import (
    ingest_all_competitions,
    ingest_competition,
    ingest_matches_task,
    ingest_scorers_task,
    ingest_team_squad_task,
)

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


@router.post("/competition", response_model=TaskStatusResponse)
def trigger_competition_ingestion(data: IngestionTrigger):
    """Trigger full ingestion (matches + scorers) for a competition. Runs async via Celery."""
    task = ingest_competition.delay(data.competition_code)
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.post("/all", response_model=TaskStatusResponse)
def trigger_all_competitions():
    """Trigger ingestion for all default competitions."""
    task = ingest_all_competitions.delay()
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.post("/matches", response_model=TaskStatusResponse)
def trigger_matches_ingestion(data: IngestionTrigger):
    """Trigger match-only ingestion for a competition."""
    task = ingest_matches_task.delay(
        data.competition_code, data.date_from, data.date_to
    )
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.post("/scorers", response_model=TaskStatusResponse)
def trigger_scorers_ingestion(competition_code: str = Query(...)):
    """Trigger scorers ingestion for a competition."""
    task = ingest_scorers_task.delay(competition_code)
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.post("/team-squad", response_model=TaskStatusResponse)
def trigger_team_squad_ingestion(data: TeamSquadTrigger):
    """Trigger squad ingestion for a team (by football-data.org team ID)."""
    task = ingest_team_squad_task.delay(data.team_id)
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str):
    """Check the status of a Celery task."""
    from app.core.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)
    return TaskStatusResponse(task_id=task_id, status=result.status)


@router.get("/logs", response_model=IngestionLogListResponse)
def list_ingestion_logs(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    job_type: str | None = None,
    db: Session = Depends(get_db),
):
    """Get paginated ingestion job logs with optional filtering."""
    items, total = get_ingestion_logs(db, page=page, size=size, status=status, job_type=job_type)
    info = paginate_info(total, page, size)
    return IngestionLogListResponse(items=items, **info)
