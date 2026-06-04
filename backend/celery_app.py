import os
from celery import Celery
from celery.schedules import crontab

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery = Celery("kirsha", broker=REDIS_URL, backend=REDIS_URL)
celery.autodiscover_tasks(["backend"])

celery.conf.broker_connection_retry_on_startup = True

celery.conf.beat_schedule = {
    "scrape-daily-6am": {
        "task": "backend.tasks.scrape_task",
        "schedule": crontab(hour=6, minute=0),
        "kwargs": {"pages": 20},
    }
}
