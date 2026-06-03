"""
Authentication endpoints — register, login, refresh, logout, password reset.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, DuplicateException, NotFoundException
from app.core.security import (
    create_access_token, create_password_reset_token, create_refresh_token,
    decode_refresh_token, hash_password, verify_password, verify_password_reset_token,
)
from app.models.models import User
from app.repositories.repos import RoleRepository, UserRepository, DepartmentRepository
from app.schemas.auth import (
    ForgotPasswordRequest, LoginRequest, RefreshRequest,
    RegisterRequest, ResetPasswordRequest, TokenResponse,
)
from app.schemas.common import APIResponse
from app.services.notifications import send_password_reset
from app.core.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=APIResponse, status_code=201,
             summary="Register a new user account")
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    user_repo = UserRepository(db)
    if await user_repo.get_by_email(body.email):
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
    await user_repo.create(user)
    logger.info("user_registered", email=user.email, role=body.role)
    return APIResponse(message="Registration successful")


@router.post("/login", response_model=TokenResponse,
             summary="Login with email and password")
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user = await UserRepository(db).get_by_email(body.email)
    if not user or not verify_password(body.password, user.hashed_password):
        if user:
            user.failed_login_attempts += 1
        raise AuthenticationError("Invalid email or password")
    if not user.is_active:
        raise AuthenticationError("Account deactivated")

    user.failed_login_attempts = 0
    user.last_login_at = datetime.now(tz=timezone.utc)
    user.last_login_ip = request.client.host if request.client else None

    role_name = user.role.name
    access = create_access_token(str(user.id), user.email, role_name)
    refresh = create_refresh_token(str(user.id), user.email, role_name)

    return TokenResponse(
        access_token=access, refresh_token=refresh,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=TokenResponse,
             summary="Refresh access token")
async def refresh(
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    from jose import JWTError
    import uuid as _uuid
    try:
        payload = decode_refresh_token(body.refresh_token)
    except JWTError:
        raise AuthenticationError("Invalid refresh token")

    user = await UserRepository(db).get_by_id(_uuid.UUID(payload["sub"]))
    if not user or not user.is_active:
        raise AuthenticationError("User not found")

    role_name = user.role.name
    return TokenResponse(
        access_token=create_access_token(str(user.id), user.email, role_name),
        refresh_token=create_refresh_token(str(user.id), user.email, role_name),
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", response_model=APIResponse,
             summary="Logout (client discards tokens)")
async def logout(user: User = Depends(get_current_user)):
    logger.info("user_logout", email=user.email)
    return APIResponse(message="Logged out successfully")


@router.post("/forgot-password", response_model=APIResponse,
             summary="Request a password reset link")
async def forgot_password(
    body: ForgotPasswordRequest,
    bg: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    user = await UserRepository(db).get_by_email(body.email)
    if user:
        token = create_password_reset_token(user.email)
        bg.add_task(send_password_reset, user.email, user.full_name, token)
    return APIResponse(message="If this email exists, a reset link has been sent")


@router.post("/reset-password", response_model=APIResponse,
             summary="Reset password using token")
async def reset_password(
    body: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    email = verify_password_reset_token(body.token)
    if not email:
        raise AuthenticationError("Invalid or expired reset token")
    user = await UserRepository(db).get_by_email(email)
    if not user:
        raise NotFoundException("User")
    user.hashed_password = hash_password(body.new_password)
    return APIResponse(message="Password reset successfully")
