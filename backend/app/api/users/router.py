"""
User management endpoints — full CRUD.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.core.exceptions import DuplicateException, NotFoundException
from app.core.security import hash_password
from app.models.models import User
from app.repositories.repos import DepartmentRepository, RoleRepository, UserRepository
from app.schemas.common import APIResponse, PaginatedResponse
from app.schemas.user import UserCreate, UserListItem, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserOut, status_code=201,
             summary="Create a new user (admin)")
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = UserRepository(db)
    if await repo.get_by_email(body.email):
        raise DuplicateException("Email")

    role = await RoleRepository(db).get_by_name(body.role)
    if not role:
        raise NotFoundException("Role")

    dept = None
    if body.department_code:
        dept = await DepartmentRepository(db).get_by_code(body.department_code)

    user = User(
        email=body.email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        roll_number=body.roll_number,
        phone=body.phone,
        role_id=role.id,
        department_id=dept.id if dept else None,
        is_active=True,
    )
    user = await repo.create(user)
    return UserOut.model_validate(user)


@router.get("/", response_model=PaginatedResponse[UserListItem],
            summary="List users with pagination and filters")
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    role: str | None = None,
    department_code: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    items, total = await UserRepository(db).list_users(page, size, role, department_code, search)
    pages = -(-total // size)
    return PaginatedResponse(
        items=[UserListItem.model_validate(u) for u in items],
        total=total, page=page, size=size, pages=pages,
    )


@router.get("/{user_id}", response_model=UserOut, summary="Get user by ID")
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current: User = Depends(get_current_user),
):
    # Students can only view their own profile
    if current.role.name == "student" and current.id != user_id:
        from app.core.exceptions import ForbiddenError
        raise ForbiddenError("Students can only view their own profile")

    user = await UserRepository(db).get_by_id(user_id)
    if not user:
        raise NotFoundException("User")
    return UserOut.model_validate(user)


@router.put("/{user_id}", response_model=UserOut, summary="Update user")
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException("User")

    if body.full_name is not None:
        user.full_name = body.full_name
    if body.phone is not None:
        user.phone = body.phone
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.department_code is not None:
        dept = await DepartmentRepository(db).get_by_code(body.department_code)
        user.department_id = dept.id if dept else None

    user = await repo.update(user)
    return UserOut.model_validate(user)


@router.delete("/{user_id}", response_model=APIResponse,
               summary="Soft-delete a user")
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise NotFoundException("User")
    await repo.soft_delete(user)
    return APIResponse(message="User deleted")
