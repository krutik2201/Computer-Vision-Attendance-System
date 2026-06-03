"""
FastAPI dependencies — JWT auth, role guards, database session.
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import Depends, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, ForbiddenError
from app.core.security import decode_access_token
from app.models.models import User
from app.repositories.repos import UserRepository

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Security(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not creds:
        raise AuthenticationError("Missing authentication token")
    try:
        payload = decode_access_token(creds.credentials)
    except JWTError:
        raise AuthenticationError("Invalid or expired token")

    user = await UserRepository(db).get_by_id(uuid.UUID(payload["sub"]))
    if not user or user.is_deleted or not user.is_active:
        raise AuthenticationError("User account inactive or not found")
    return user


def require_roles(*roles: str):
    """RBAC dependency factory."""
    async def guard(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.name if user.role else ""
        if role_name not in roles:
            raise ForbiddenError(f"Required role(s): {', '.join(roles)}")
        return user
    return guard


# Convenience shortcuts
require_admin = require_roles(UserRole.ADMIN)
require_teacher = require_roles(UserRole.ADMIN, UserRole.TEACHER)
require_any = get_current_user
