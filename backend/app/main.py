"""
FastAPI application entry point — middleware, routes, lifespan.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.auth.router import router as auth_router
from app.api.users.router import router as users_router
from app.api.attendance.router import router as attendance_router
from app.api.recognition.router import router as recognition_router
from app.api.routers import analytics_router, cameras_router, reports_router
from app.core.config import settings
from app.core.database import check_db_connection, create_tables
from app.core.exceptions import register_exception_handlers
from app.core.logger import get_logger, setup_logging
from app.core.redis import close_redis
from app.middleware.audit import AuditMiddleware
from app.monitoring.metrics import MetricsMiddleware, metrics_endpoint

logger = get_logger(__name__)
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    setup_logging()
    logger.info("starting", app=settings.APP_NAME, env=settings.APP_ENV)

    if await check_db_connection():
        logger.info("database_connected")
        if settings.APP_ENV in ("development", "test"):
            await create_tables()
            await _seed_roles_and_admin()
    else:
        logger.error("database_unreachable")

    for d in (settings.UPLOAD_DIR, settings.FACE_IMAGES_DIR, settings.REPORTS_DIR):
        os.makedirs(d, exist_ok=True)

    yield

    await close_redis()
    logger.info("shutdown_complete")


async def _seed_roles_and_admin() -> None:
    """Bootstrap roles and the first admin user on fresh databases."""
    from app.core.database import get_db_context
    from app.core.security import hash_password
    from app.models.models import Department, Role, User
    from sqlalchemy import select

    async with get_db_context() as db:
        for name, display in [("admin", "Admin"), ("teacher", "Teacher"), ("student", "Student")]:
            existing = (await db.execute(select(Role).where(Role.name == name))).scalar_one_or_none()
            if not existing:
                db.add(Role(name=name, display_name=display))

        # Seed a default department
        if not (await db.execute(select(Department).where(Department.code == "CS"))).scalar_one_or_none():
            db.add(Department(name="Computer Science", code="CS"))

        await db.flush()

        admin_email = settings.FIRST_ADMIN_EMAIL
        admin_exists = (await db.execute(select(User).where(User.email == admin_email))).scalar_one_or_none()
        if not admin_exists:
            admin_role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one()
            db.add(User(
                email=admin_email,
                hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
                full_name=settings.FIRST_ADMIN_NAME,
                role_id=admin_role.id,
                is_active=True,
                is_verified=True,
            ))
            logger.info("admin_seeded", email=admin_email)


# ── Application ────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Computer Vision Attendance System — production backend with FaceNet-based "
        "facial recognition, real-time attendance tracking, analytics dashboards, "
        "and CSV/Excel/PDF report generation."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── Middleware stack ───────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
register_exception_handlers(app)

app.add_middleware(AuditMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ─────────────────────────────────────────────────────────────────
P = settings.API_PREFIX
app.include_router(auth_router, prefix=P)
app.include_router(users_router, prefix=P)
app.include_router(attendance_router, prefix=P)
app.include_router(recognition_router, prefix=P)
app.include_router(cameras_router, prefix=P)
app.include_router(analytics_router, prefix=P)
app.include_router(reports_router, prefix=P)

app.add_route("/metrics", metrics_endpoint, include_in_schema=False)


@app.get("/health", tags=["System"], summary="Health check")
async def health():
    db_ok = await check_db_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "unreachable",
    }
