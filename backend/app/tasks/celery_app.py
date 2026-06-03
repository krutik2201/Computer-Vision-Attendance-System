"""Celery application and beat schedule."""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "attendance_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "mark-absent-daily": {
            "task": "app.tasks.tasks.mark_absent_users",
            "schedule": crontab(hour=23, minute=59),
        },
        "clean-old-logs": {
            "task": "app.tasks.tasks.clean_old_logs",
            "schedule": crontab(hour=2, minute=0, day_of_week="sunday"),
        },
    },
)
