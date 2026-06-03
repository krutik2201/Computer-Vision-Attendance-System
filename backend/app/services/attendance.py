"""
Attendance Service — mark, query, and enforce attendance business rules.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Sequence, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import AttendanceStatus
from app.core.exceptions import AttendanceError
from app.core.logger import get_logger
from app.models.models import Attendance, AttendanceLog
from app.repositories.repos import AttendanceRepository

logger = get_logger(__name__)


def _today_start() -> datetime:
    return datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


class AttendanceService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._repo = AttendanceRepository(db)

    async def mark_attendance(
        self,
        user_id: uuid.UUID,
        confidence: float,
        camera_id: Optional[uuid.UUID] = None,
        ip_address: Optional[str] = None,
    ) -> Attendance:
        """Mark attendance for a user — enforces once-per-day rule."""
        now = datetime.now(tz=timezone.utc)

        # Duplicate check
        existing = await self._repo.get_today(user_id)
        if existing:
            raise AttendanceError("Attendance already marked for today")

        # Late check
        cutoff = now.replace(
            hour=settings.ATTENDANCE_START_HOUR,
            minute=settings.ATTENDANCE_LATE_AFTER_MINUTES,
            second=0, microsecond=0,
        )
        is_late = now > cutoff
        status = AttendanceStatus.LATE if is_late else AttendanceStatus.PRESENT

        attendance = Attendance(
            user_id=user_id,
            date=_today_start(),
            check_in_time=now,
            status=status,
            is_late=is_late,
            recognition_confidence=confidence,
            camera_id=camera_id,
        )
        await self._repo.create(attendance)

        # Log the event
        log = AttendanceLog(
            attendance_id=attendance.id,
            user_id=user_id,
            action="check_in",
            timestamp=now,
            confidence=confidence,
            camera_id=camera_id,
            ip_address=ip_address,
        )
        self.db.add(log)

        logger.info("attendance_marked", user_id=str(user_id), status=status, late=is_late)
        return attendance

    async def get_by_id(self, attendance_id: uuid.UUID) -> Optional[Attendance]:
        from sqlalchemy import select
        from app.models.models import Attendance
        return (await self.db.execute(
            select(Attendance).where(Attendance.id == attendance_id)
        )).scalar_one_or_none()

    async def get_user_history(
        self, user_id: uuid.UUID, page: int = 1, size: int = 20,
    ) -> Tuple[Sequence[Attendance], int]:
        return await self._repo.list_by_user(user_id, page, size)

    async def list_attendance(
        self, page: int = 1, size: int = 20,
        start: Optional[datetime] = None, end: Optional[datetime] = None,
        status: Optional[str] = None, user_id: Optional[uuid.UUID] = None,
    ) -> Tuple[Sequence[Attendance], int]:
        return await self._repo.list_all(page, size, start, end, status, user_id)
