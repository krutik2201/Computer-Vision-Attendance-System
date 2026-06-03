"""
Security utilities — password hashing, JWT token lifecycle, API keys.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings


# ── Password Hashing ──────────────────────────────────────────────────────
def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


# ── JWT Helpers ────────────────────────────────────────────────────────────
def _create_token(payload: dict[str, Any], secret: str, delta: timedelta) -> str:
    now = datetime.now(tz=timezone.utc)
    payload.update({"iat": now, "exp": now + delta, "jti": secrets.token_urlsafe(16)})
    return jwt.encode(payload, secret, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str, email: str, role: str) -> str:
    return _create_token(
        {"sub": user_id, "email": email, "role": role, "type": "access"},
        settings.JWT_SECRET_KEY,
        timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str, email: str, role: str) -> str:
    return _create_token(
        {"sub": user_id, "email": email, "role": role, "type": "refresh"},
        settings.JWT_REFRESH_SECRET_KEY,
        timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_access_token(token: str) -> dict:
    """Returns payload dict. Raises JWTError on invalid/expired."""
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    if payload.get("type") != "access":
        raise JWTError("Invalid token type")
    return payload


def decode_refresh_token(token: str) -> dict:
    payload = jwt.decode(token, settings.JWT_REFRESH_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    if payload.get("type") != "refresh":
        raise JWTError("Invalid token type")
    return payload


def create_password_reset_token(email: str) -> str:
    return _create_token(
        {"sub": email, "type": "password_reset"},
        settings.SECRET_KEY,
        timedelta(hours=1),
    )


def verify_password_reset_token(token: str) -> Optional[str]:
    try:
        p = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return p["sub"] if p.get("type") == "password_reset" else None
    except JWTError:
        return None
