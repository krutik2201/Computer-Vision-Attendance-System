"""
Repository layer — database CRUD operations.
Keeps SQL concerns out of the service layer.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Sequence, Tuple

from sqlalchemy import func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.models import (
    Attendance, AttendanceLog, AuditLog, Camera, Department,
    FaceEmbedding, RecognitionEvent, Role, User,
)


# ── User Repository ───────────────────────────────────────────────────────
class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        q = select(User).options(
            joinedload(User.role), joinedload(User.department)
        ).where(User.id == user_id, User.is_deleted == False)
        return (await self.db.execute(q)).unique().scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        q = select(User).options(
            joinedload(User.role), joinedload(User.department)
        ).where(User.email == email, User.is_deleted == False)
        return (await self.db.execute(q)).unique().scalar_one_or_none()

    async def list_users(
        self, page: int = 1, size: int = 20,
        role: Optional[str] = None,
        department_code: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[Sequence[User], int]:
        q = select(User).options(
            joinedload(User.role), joinedload(User.department)
        ).where(User.is_deleted == False)

        count_q = select(func.count()).select_from(User).where(User.is_deleted == False)

        if role:
            q = q.join(User.role).where(Role.name == role)
            count_q = count_q.join(User.role).where(Role.name == role)
        if department_code:
            q = q.join(User.department).where(Department.code == department_code)
            count_q = count_q.join(User.department).where(Department.code == department_code)
        if search:
            like = f"%{search}%"
            q = q.where(User.full_name.ilike(like) | User.email.ilike(like))
            count_q = count_q.where(User.full_name.ilike(like) | User.email.ilike(like))

        total = (await self.db.execute(count_q)).scalar() or 0
        q = q.order_by(User.created_at.desc()).offset((page - 1) * size).limit(size)
        items = (await self.db.execute(q)).unique().scalars().all()
        return items, total

    async def create(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user, ["role", "department"])
        return user

    async def update(self, user: User) -> User:
        await self.db.flush()
        await self.db.refresh(user, ["role", "department"])
        return user

    async def soft_delete(self, user: User) -> None:
        user.is_deleted = True
        user.deleted_at = datetime.now(tz=timezone.utc)
        await self.db.flush()


# ── Role / Department helpers ──────────────────────────────────────────────
class RoleRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_name(self, name: str) -> Optional[Role]:
        return (await self.db.execute(
            select(Role).where(Role.name == name)
        )).scalar_one_or_none()


class DepartmentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_code(self, code: str) -> Optional[Department]:
        return (await self.db.execute(
            select(Department).where(Department.code == code, Department.is_deleted == False)
        )).scalar_one_or_none()


# ── FaceEmbedding Repository ──────────────────────────────────────────────
class FaceEmbeddingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_primary(self) -> Sequence[FaceEmbedding]:
        q = select(FaceEmbedding).where(FaceEmbedding.is_primary == True, FaceEmbedding.is_deleted == False)
        return (await self.db.execute(q)).scalars().all()

    async def get_by_user(self, user_id: uuid.UUID) -> Sequence[FaceEmbedding]:
        q = select(FaceEmbedding).where(
            FaceEmbedding.user_id == user_id, FaceEmbedding.is_deleted == False
        )
        return (await self.db.execute(q)).scalars().all()

    async def deactivate_primary(self, user_id: uuid.UUID) -> None:
        q = select(FaceEmbedding).where(
            FaceEmbedding.user_id == user_id, FaceEmbedding.is_primary == True
        )
        for emb in (await self.db.execute(q)).scalars().all():
            emb.is_primary = False

    async def create(self, emb: FaceEmbedding) -> FaceEmbedding:
        self.db.add(emb)
        await self.db.flush()
        return emb


# ── Attendance Repository ─────────────────────────────────────────────────
class AttendanceRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_today(self, user_id: uuid.UUID) -> Optional[Attendance]:
        today = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        q = select(Attendance).where(
            Attendance.user_id == user_id,
            Attendance.date >= today,
            Attendance.date < tomorrow,
        )
        return (await self.db.execute(q)).scalar_one_or_none()

    async def create(self, att: Attendance) -> Attendance:
        self.db.add(att)
        await self.db.flush()
        return att

    async def list_by_user(
        self, user_id: uuid.UUID, page: int = 1, size: int = 20,
    ) -> Tuple[Sequence[Attendance], int]:
        total = (await self.db.execute(
            select(func.count()).select_from(Attendance).where(Attendance.user_id == user_id)
        )).scalar() or 0
        items = (await self.db.execute(
            select(Attendance).where(Attendance.user_id == user_id)
            .order_by(Attendance.date.desc()).offset((page - 1) * size).limit(size)
        )).scalars().all()
        return items, total

    async def list_all(
        self, page: int = 1, size: int = 20,
        start: Optional[datetime] = None, end: Optional[datetime] = None,
        status: Optional[str] = None, user_id: Optional[uuid.UUID] = None,
    ) -> Tuple[Sequence[Attendance], int]:
        q = select(Attendance)
        count_q = select(func.count()).select_from(Attendance)

        if start:
            q = q.where(Attendance.date >= start)
            count_q = count_q.where(Attendance.date >= start)
        if end:
            q = q.where(Attendance.date < end)
            count_q = count_q.where(Attendance.date < end)
        if status:
            q = q.where(Attendance.status == status)
            count_q = count_q.where(Attendance.status == status)
        if user_id:
            q = q.where(Attendance.user_id == user_id)
            count_q = count_q.where(Attendance.user_id == user_id)

        total = (await self.db.execute(count_q)).scalar() or 0
        items = (await self.db.execute(
            q.order_by(Attendance.date.desc()).offset((page - 1) * size).limit(size)
        )).scalars().all()
        return items, total

    async def count_by_status_today(self, status: str) -> int:
        today = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        return (await self.db.execute(
            select(func.count()).select_from(Attendance).where(
                Attendance.date >= today, Attendance.date < tomorrow,
                Attendance.status == status,
            )
        )).scalar() or 0

    async def count_today_total(self) -> int:
        today = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        return (await self.db.execute(
            select(func.count()).select_from(Attendance).where(
                Attendance.date >= today, Attendance.date < tomorrow,
            )
        )).scalar() or 0


# ── Camera Repository ─────────────────────────────────────────────────────
class CameraRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, camera_id: uuid.UUID) -> Optional[Camera]:
        return (await self.db.execute(
            select(Camera).where(Camera.id == camera_id, Camera.is_deleted == False)
        )).scalar_one_or_none()

    async def list_all(self) -> Sequence[Camera]:
        return (await self.db.execute(
            select(Camera).where(Camera.is_deleted == False).order_by(Camera.created_at.desc())
        )).scalars().all()

    async def create(self, cam: Camera) -> Camera:
        self.db.add(cam)
        await self.db.flush()
        return cam

    async def count_online(self) -> int:
        return (await self.db.execute(
            select(func.count()).select_from(Camera).where(
                Camera.status == "online", Camera.is_deleted == False
            )
        )).scalar() or 0


# ── Recognition Event Repository ──────────────────────────────────────────
class RecognitionEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, event: RecognitionEvent) -> RecognitionEvent:
        self.db.add(event)
        await self.db.flush()
        return event
