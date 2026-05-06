from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.database import get_db
from app.schemas.prediction import (
    PerformancePredictionResponse,
    PredictionListResponse,
    SimilarPlayer,
    SimilarPlayerListResponse,
    TrainingResponse,
)
from app.services import prediction_service

router = APIRouter(tags=["predictions"])


@router.get("/predictions", response_model=PredictionListResponse)
def list_predictions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    position: str | None = None,
    trend: str | None = None,
    min_confidence: float | None = Query(None, ge=0, le=1),
    db: Session = Depends(get_db),
):
    """List latest performance predictions for all players."""
    items, total = prediction_service.get_predictions_list(
        db, page=page, size=size,
        position=position, trend=trend, min_confidence=min_confidence,
    )
    info = paginate_info(total, page, size)
    return PredictionListResponse(items=items, **info)


@router.get(
    "/players/{player_id}/predictions",
    response_model=PerformancePredictionResponse,
)
def get_player_prediction(
    player_id: int,
    db: Session = Depends(get_db),
):
    """Get performance prediction for a specific player."""
    result = prediction_service.get_prediction(db, player_id)
    if not result:
        raise HTTPException(
            status_code=404,
            detail="No prediction found. Ensure models are trained and player has sufficient match data.",
        )
    return result


@router.get(
    "/players/{player_id}/similar",
    response_model=SimilarPlayerListResponse,
)
def get_similar_players(
    player_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get similar players based on KMeans clustering."""
    all_similar = prediction_service.get_similar_players_for(db, player_id)
    total = len(all_similar)
    start = (page - 1) * size
    items = all_similar[start : start + size]
    info = paginate_info(total, page, size)
    return SimilarPlayerListResponse(items=items, **info)


@router.post("/predictions/train", response_model=TrainingResponse)
def trigger_training():
    """Trigger async model training via Celery ML queue."""
    from app.tasks.ml import train_models_task

    task = train_models_task.delay()
    return TrainingResponse(task_id=task.id, status="training_started")


@router.post("/predictions/predict", response_model=TrainingResponse)
def trigger_batch_prediction():
    """Trigger async batch prediction for all tracked players."""
    from app.tasks.ml import run_batch_predictions_task

    task = run_batch_predictions_task.delay()
    return TrainingResponse(task_id=task.id, status="prediction_started")
