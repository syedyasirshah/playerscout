from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "scoutlens",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    # Reliability & performance
    task_time_limit=600,
    task_soft_time_limit=540,
    worker_max_tasks_per_child=100,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_routes={
        "app.tasks.ingestion.*": {"queue": "ingestion"},
        "app.tasks.ml.*": {"queue": "ml"},
        "app.tasks.alerts.*": {"queue": "alerts"},
        "app.tasks.dashboard.*": {"queue": "ml"},
        "app.tasks.metrics.*": {"queue": "ml"},
    },
)

celery_app.autodiscover_tasks(["app.tasks"])
