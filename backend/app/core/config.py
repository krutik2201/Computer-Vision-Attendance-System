"""
Application configuration — loaded from environment via Pydantic Settings.
"""
from __future__ import annotations

import secrets
from functools import lru_cache
from typing import Any, List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────
    APP_NAME: str = "CV Attendance System"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = secrets.token_urlsafe(64)
    API_PREFIX: str = "/api/v1"

    # ── Database ───────────────────────────────────────────────────────────
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "attendance_user"
    POSTGRES_PASSWORD: str = "attendance_pass"
    POSTGRES_DB: str = "attendance_db"
    DATABASE_URL: Optional[str] = None
    SYNC_DATABASE_URL: Optional[str] = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def build_async_db_url(cls, v: Optional[str], info: Any) -> str:
        if v:
            return v
        d = info.data
        return (
            f"postgresql+asyncpg://{d['POSTGRES_USER']}:{d['POSTGRES_PASSWORD']}"
            f"@{d['POSTGRES_HOST']}:{d['POSTGRES_PORT']}/{d['POSTGRES_DB']}"
        )

    @field_validator("SYNC_DATABASE_URL", mode="before")
    @classmethod
    def build_sync_db_url(cls, v: Optional[str], info: Any) -> str:
        if v:
            return v
        d = info.data
        return (
            f"postgresql+psycopg2://{d['POSTGRES_USER']}:{d['POSTGRES_PASSWORD']}"
            f"@{d['POSTGRES_HOST']}:{d['POSTGRES_PORT']}/{d['POSTGRES_DB']}"
        )

    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False

    # ── Redis ──────────────────────────────────────────────────────────────
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    REDIS_URL: Optional[str] = None

    @field_validator("REDIS_URL", mode="before")
    @classmethod
    def build_redis_url(cls, v: Optional[str], info: Any) -> str:
        if v:
            return v
        d = info.data
        auth = f":{d['REDIS_PASSWORD']}@" if d.get("REDIS_PASSWORD") else ""
        return f"redis://{auth}{d['REDIS_HOST']}:{d['REDIS_PORT']}/{d['REDIS_DB']}"

    # ── Celery ─────────────────────────────────────────────────────────────
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    @field_validator("CELERY_BROKER_URL", mode="before")
    @classmethod
    def build_celery_broker(cls, v: Optional[str], info: Any) -> str:
        return v or info.data.get("REDIS_URL") or "redis://localhost:6379/1"

    @field_validator("CELERY_RESULT_BACKEND", mode="before")
    @classmethod
    def build_celery_backend(cls, v: Optional[str], info: Any) -> str:
        return v or info.data.get("REDIS_URL") or "redis://localhost:6379/2"

    # ── JWT ────────────────────────────────────────────────────────────────
    JWT_SECRET_KEY: str = secrets.token_urlsafe(64)
    JWT_REFRESH_SECRET_KEY: str = secrets.token_urlsafe(64)
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── CORS ───────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ── Rate Limiting ──────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60

    # ── Email / SMTP ───────────────────────────────────────────────────────
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TLS: bool = True
    EMAIL_FROM: str = "noreply@attendance.com"

    # ── Face Recognition ───────────────────────────────────────────────────
    FACE_RECOGNITION_THRESHOLD: float = 0.6
    FACE_DETECTION_CONFIDENCE: float = 0.8
    FACENET_MODEL: str = "Facenet512"
    FACE_EMBEDDING_DIM: int = 512

    # ── File Storage ───────────────────────────────────────────────────────
    UPLOAD_DIR: str = "uploads"
    FACE_IMAGES_DIR: str = "uploads/faces"
    REPORTS_DIR: str = "uploads/reports"
    MAX_UPLOAD_SIZE_MB: int = 10

    # ── Attendance Rules ───────────────────────────────────────────────────
    ATTENDANCE_START_HOUR: int = 8
    ATTENDANCE_END_HOUR: int = 18
    ATTENDANCE_LATE_AFTER_MINUTES: int = 15

    # ── Monitoring ─────────────────────────────────────────────────────────
    METRICS_ENABLED: bool = True

    # ── Superuser Bootstrap ────────────────────────────────────────────────
    FIRST_ADMIN_EMAIL: str = "admin@attendance.com"
    FIRST_ADMIN_PASSWORD: str = "Admin@123456"
    FIRST_ADMIN_NAME: str = "System Admin"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
