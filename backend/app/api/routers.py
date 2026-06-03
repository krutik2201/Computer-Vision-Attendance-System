"""
Camera management, analytics, and report export endpoints.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin, require_teacher
from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.models.models import Camera, User
from app.repositories.repos import CameraRepository
from app.schemas.common import APIResponse
from app.schemas.domain import (
    CameraCreate, CameraOut, CameraUpdate,
    DailyStats, DashboardStats, MonthlyStats,
)
from app.services.analytics import AnalyticsService
from app.services.reports import ReportService

# ── Cameras ────────────────────────────────────────────────────────────────
cameras_router = APIRouter(prefix="/cameras", tags=["Cameras"])


@cameras_router.post("/", response_model=CameraOut, status_code=201,
                     summary="Register a new camera")
async def create_camera(
    body: CameraCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    cam = Camera(**body.model_dump())
    cam = await CameraRepository(db).create(cam)
    return CameraOut.model_validate(cam)


@cameras_router.get("/", response_model=List[CameraOut],
                    summary="List all cameras")
async def list_cameras(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    items = await CameraRepository(db).list_all()
    return [CameraOut.model_validate(c) for c in items]


@cameras_router.put("/{camera_id}", response_model=CameraOut,
                    summary="Update camera details")
async def update_camera(
    camera_id: uuid.UUID,
    body: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = CameraRepository(db)
    cam = await repo.get_by_id(camera_id)
    if not cam:
        raise NotFoundException("Camera")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(cam, k, v)
    await db.flush()
    return CameraOut.model_validate(cam)


@cameras_router.delete("/{camera_id}", response_model=APIResponse,
                       summary="Soft-delete a camera")
async def delete_camera(
    camera_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = CameraRepository(db)
    cam = await repo.get_by_id(camera_id)
    if not cam:
        raise NotFoundException("Camera")
    cam.is_deleted = True
    cam.deleted_at = datetime.now(tz=timezone.utc)
    return APIResponse(message="Camera deleted")


# ── Analytics ──────────────────────────────────────────────────────────────
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


@analytics_router.get("/dashboard", response_model=DashboardStats,
                      summary="Dashboard overview statistics")
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    return await AnalyticsService(db).dashboard()


@analytics_router.get("/daily", response_model=List[DailyStats],
                      summary="Daily attendance stats for past N days")
async def daily_stats(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    return await AnalyticsService(db).daily_stats(days)


@analytics_router.get("/monthly", response_model=MonthlyStats,
                      summary="Monthly attendance summary")
async def monthly_stats(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    return await AnalyticsService(db).monthly_stats(year, month)


# ── Reports ────────────────────────────────────────────────────────────────
reports_router = APIRouter(prefix="/reports", tags=["Reports"])


def _parse_filters(
    start_date: Optional[date],
    end_date: Optional[date],
    department_code: Optional[str],
    user_id: Optional[uuid.UUID],
    status: Optional[str],
) -> dict:
    return {
        "start_date": start_date,
        "end_date": end_date,
        "department_code": department_code,
        "user_id": user_id,
        "status": status,
    }


@reports_router.get("/attendance", summary="Get attendance report data as JSON")
async def report_data(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_code: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = ReportService(db)
    data = await svc.get_attendance_data(
        **_parse_filters(start_date, end_date, department_code, user_id, status)
    )
    return {"success": True, "data": data, "total": len(data)}


@reports_router.get("/export/csv", summary="Export attendance as CSV")
async def export_csv(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_code: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = ReportService(db)
    csv_bytes = await svc.generate_csv(
        **_parse_filters(start_date, end_date, department_code, user_id, status)
    )
    import io
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )


@reports_router.get("/export/excel", summary="Export attendance as Excel")
async def export_excel(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_code: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = ReportService(db)
    data = await svc.generate_excel(
        **_parse_filters(start_date, end_date, department_code, user_id, status)
    )
    import io
    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=attendance_report.xlsx"},
    )


@reports_router.get("/export/pdf", summary="Export attendance as PDF")
async def export_pdf(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_code: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = ReportService(db)
    data = await svc.generate_pdf(
        **_parse_filters(start_date, end_date, department_code, user_id, status)
    )
    import io
    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=attendance_report.pdf"},
    )
