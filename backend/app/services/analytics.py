"""
Analytics Service — dashboard, daily, and monthly statistics.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta, date
from typing import Dict, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AttendanceStatus
from app.core.logger import get_logger
from app.models.models import Attendance, Camera, Department, Role, User
from app.repositories.repos import AttendanceRepository, CameraRepository
from app.schemas.domain import DailyStats, DashboardStats, MonthlyStats

logger = get_logger(__name__)


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._att_repo = AttendanceRepository(db)
        self._cam_repo = CameraRepository(db)

    async def dashboard(self) -> DashboardStats:
        total_users = (await self.db.execute(
            select(func.count()).select_from(User).where(User.is_deleted == False)
        )).scalar() or 0

        total_students = (await self.db.execute(
            select(func.count()).select_from(User).join(Role).where(
                User.is_deleted == False, Role.name == "student"
            )
        )).scalar() or 0

        total_teachers = (await self.db.execute(
            select(func.count()).select_from(User).join(Role).where(
                User.is_deleted == False, Role.name == "teacher"
            )
        )).scalar() or 0

        present = await self._att_repo.count_by_status_today(AttendanceStatus.PRESENT)
        late = await self._att_repo.count_by_status_today(AttendanceStatus.LATE)
        present_total = present + late
        absent = max(total_users - present_total, 0)
        rate = round(present_total / max(total_users, 1) * 100, 2)
        cameras_online = await self._cam_repo.count_online()

        return DashboardStats(
            total_users=total_users,
            total_students=total_students,
            total_teachers=total_teachers,
            present_today=present_total,
            absent_today=absent,
            late_today=late,
            attendance_rate=rate,
            cameras_online=cameras_online,
        )

    async def daily_stats(self, days: int = 30) -> List[DailyStats]:
        results: List[DailyStats] = []
        today = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

        for i in range(days - 1, -1, -1):
            day_start = today - timedelta(days=i)
            day_end = day_start + timedelta(days=1)

            present = (await self.db.execute(
                select(func.count()).select_from(Attendance).where(
                    Attendance.date >= day_start, Attendance.date < day_end,
                    Attendance.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.LATE]),
                )
            )).scalar() or 0

            absent = (await self.db.execute(
                select(func.count()).select_from(Attendance).where(
                    Attendance.date >= day_start, Attendance.date < day_end,
                    Attendance.status == AttendanceStatus.ABSENT,
                )
            )).scalar() or 0

            late = (await self.db.execute(
                select(func.count()).select_from(Attendance).where(
                    Attendance.date >= day_start, Attendance.date < day_end,
                    Attendance.status == AttendanceStatus.LATE,
                )
            )).scalar() or 0

            total = present + absent
            rate = round(present / max(total, 1) * 100, 2)

            results.append(DailyStats(
                date=day_start.date(), present=present, absent=absent, late=late, rate=rate,
            ))

        return results

    async def monthly_stats(self, year: int, month: int) -> MonthlyStats:
        month_start = datetime(year, month, 1, tzinfo=timezone.utc)
        if month == 12:
            month_end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            month_end = datetime(year, month + 1, 1, tzinfo=timezone.utc)

        total_days = (month_end - month_start).days

        present = (await self.db.execute(
            select(func.count()).select_from(Attendance).where(
                Attendance.date >= month_start, Attendance.date < month_end,
                Attendance.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.LATE]),
            )
        )).scalar() or 0

        absent = (await self.db.execute(
            select(func.count()).select_from(Attendance).where(
                Attendance.date >= month_start, Attendance.date < month_end,
                Attendance.status == AttendanceStatus.ABSENT,
            )
        )).scalar() or 0

        total = present + absent
        avg_rate = round(present / max(total, 1) * 100, 2)

        return MonthlyStats(
            month=f"{year}-{month:02d}",
            total_days=total_days,
            avg_present=round(present / max(total_days, 1), 1),
            avg_absent=round(absent / max(total_days, 1), 1),
            avg_rate=avg_rate,
        )
