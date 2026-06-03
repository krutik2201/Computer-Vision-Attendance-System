"""
Attendance endpoints — mark, list, get, history.
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin, require_teacher
from app.core.database import get_db
from app.core.exceptions import AttendanceError, NotFoundException, RecognitionError
from app.models.models import User
from app.schemas.domain import AttendanceHistoryResponse, AttendanceOut, MarkAttendanceRequest
from app.services.attendance import AttendanceService
from app.services.face_recognition import FaceRecognitionService

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post("/mark", response_model=AttendanceOut,
             status_code=201, summary="Mark attendance via face recognition")
async def mark_attendance(
    request: Request,
    image: UploadFile = File(..., description="Face image for recognition"),
    camera_id: Optional[uuid.UUID] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await image.read()

    # Verify user's face
    face_svc = FaceRecognitionService(db)
    matched, confidence = await face_svc.verify(current_user.id, data)
    if not matched:
        raise RecognitionError("Face verification failed — identity not confirmed")

    ip = request.client.host if request.client else None
    att_svc = AttendanceService(db)
    attendance = await att_svc.mark_attendance(
        user_id=current_user.id,
        confidence=confidence,
        camera_id=camera_id,
        ip_address=ip,
    )
    return AttendanceOut.model_validate(attendance)


@router.get("/", response_model=AttendanceHistoryResponse,
            summary="List all attendance records (admin/teacher)")
async def list_attendance(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = AttendanceService(db)
    items, total = await svc.list_attendance(page=page, size=size, status=status, user_id=user_id)
    pages = -(-total // size)
    return AttendanceHistoryResponse(
        items=[AttendanceOut.model_validate(a) for a in items],
        total=total, page=page, size=size, pages=pages,
    )


@router.get("/history", response_model=AttendanceHistoryResponse,
            summary="Get own attendance history")
async def own_history(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    svc = AttendanceService(db)
    items, total = await svc.get_user_history(current_user.id, page, size)
    pages = -(-total // size)
    return AttendanceHistoryResponse(
        items=[AttendanceOut.model_validate(a) for a in items],
        total=total, page=page, size=size, pages=pages,
    )


@router.get("/user/{user_id}", response_model=AttendanceHistoryResponse,
            summary="Get attendance history for a specific user (admin/teacher)")
async def user_history(
    user_id: uuid.UUID,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_teacher),
):
    svc = AttendanceService(db)
    items, total = await svc.get_user_history(user_id, page, size)
    pages = -(-total // size)
    return AttendanceHistoryResponse(
        items=[AttendanceOut.model_validate(a) for a in items],
        total=total, page=page, size=size, pages=pages,
    )


@router.get("/{attendance_id}", response_model=AttendanceOut,
            summary="Get single attendance record")
async def get_attendance(
    attendance_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    svc = AttendanceService(db)
    att = await svc.get_by_id(attendance_id)
    if not att:
        raise NotFoundException("Attendance")
    return AttendanceOut.model_validate(att)
