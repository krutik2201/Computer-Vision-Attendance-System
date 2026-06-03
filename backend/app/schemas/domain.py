"""Attendance, recognition, camera, analytics, and report schemas."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Recognition ──────────────────────────────────────────────────────────────
class FaceRegisterResponse(BaseModel):
    user_id: uuid.UUID
    embedding_id: uuid.UUID
    confidence: float
    message: str


class RecognitionResponse(BaseModel):
    recognized: bool
    user_id: Optional[uuid.UUID] = None
    name: Optional[str] = None
    confidence: float = 0.0
    result: str   # identified / unknown / low_confidence


class VerifyRequest(BaseModel):
    user_id: uuid.UUID


# ── Attendance ───────────────────────────────────────────────────────────────
class MarkAttendanceRequest(BaseModel):
    camera_id: Optional[uuid.UUID] = None


class AttendanceOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    date: datetime
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    status: str
    is_late: bool
    duration_minutes: Optional[int]
    recognition_confidence: Optional[float]
    camera_id: Optional[uuid.UUID]
    remarks: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}


class AttendanceHistoryResponse(BaseModel):
    items: List[AttendanceOut]
    total: int
    page: int
    size: int
    pages: int


# ── Camera ───────────────────────────────────────────────────────────────────
class CameraCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    location: Optional[str] = None
    ip_address: Optional[str] = None
    stream_url: Optional[str] = None


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    ip_address: Optional[str] = None
    stream_url: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None


class CameraOut(BaseModel):
    id: uuid.UUID
    name: str
    location: Optional[str]
    ip_address: Optional[str]
    stream_url: Optional[str]
    status: str
    is_active: bool
    last_heartbeat: Optional[datetime]
    created_at: datetime
    model_config = {"from_attributes": True}


# ── Analytics ────────────────────────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_users: int
    total_students: int
    total_teachers: int
    present_today: int
    absent_today: int
    late_today: int
    attendance_rate: float
    cameras_online: int


class DailyStats(BaseModel):
    date: date
    present: int
    absent: int
    late: int
    rate: float


class MonthlyStats(BaseModel):
    month: str
    total_days: int
    avg_present: float
    avg_absent: float
    avg_rate: float
    department_breakdown: Optional[List[Dict[str, Any]]] = None


# ── Reports ──────────────────────────────────────────────────────────────────
class ReportFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    department_code: Optional[str] = None
    user_id: Optional[uuid.UUID] = None
    status: Optional[str] = None
