from app.core.celery_app import celery_app  # noqa: F401

import app.tasks.dashboard  # noqa: F401
import app.tasks.ingestion  # noqa: F401
import app.tasks.metrics  # noqa: F401
import app.tasks.ml  # noqa: F401
