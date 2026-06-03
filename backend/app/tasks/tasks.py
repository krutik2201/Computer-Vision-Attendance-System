"""Celery background tasks."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone, timedelta

from app.tasks.celery_app import celery_app
from app.core.logger import get_logger

logger = get_logger(__name__)


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3, name="app.tasks.tasks.mark_absent_users")
def mark_absent_users(self):
    """Daily: mark users who didn't check in as ABSENT."""
    async def _inner():
        from app.core.database import get_db_context
        from app.models.models import Attendance, User
        from sqlalchemy import select

        today = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)

        async with get_db_context() as db:
            users = (await db.execute(
                select(User).where(User.is_active == True, User.is_deleted == False)
            )).scalars().all()
            count = 0
            for user in users:
                existing = (await db.execute(
                    select(Attendance).where(
                        Attendance.user_id == user.id,
                        Attendance.date >= today, Attendance.date < tomorrow,
                    )
                )).scalar_one_or_none()
                if not existing:
                    db.add(Attendance(user_id=user.id, date=today, status="absent"))
                    count += 1
            logger.info("absent_marked", count=count)
            return count

    try:
        return _run(_inner())
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="app.tasks.tasks.clean_old_logs")
def clean_old_logs():
    """Weekly: remove audit logs older than 90 days."""
    async def _inner():
        from app.core.database import get_db_context
        from app.models.models import AuditLog
        from sqlalchemy import delete

        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=90)
        async with get_db_context() as db:
            result = await db.execute(
                delete(AuditLog).where(AuditLog.created_at < cutoff)
            )
            logger.info("old_logs_cleaned", deleted=result.rowcount)
            return result.rowcount

    return _run(_inner())


@celery_app.task(name="app.tasks.tasks.send_email_task")
def send_email_task(to: str, subject: str, html: str):
    """Fire-and-forget email."""
    async def _inner():
        from app.services.notifications import send_email
        await send_email([to], subject, html)
    _run(_inner())
