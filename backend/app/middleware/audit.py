"""
Audit log middleware — records every API request to the audit_logs table.
"""
from __future__ import annotations

import time
import uuid
from typing import Optional

from fastapi import Request, Response
from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.database import AsyncSessionLocal
from app.core.logger import get_logger
from app.core.security import decode_access_token
from app.models.models import AuditLog

logger = get_logger(__name__)
_SKIP = {"/health", "/metrics", "/docs", "/openapi.json", "/redoc"}


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if any(request.url.path.startswith(p) for p in _SKIP):
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        elapsed = int((time.perf_counter() - start) * 1000)

        user_id: Optional[uuid.UUID] = None
        auth = request.headers.get("authorization", "")
        if auth.startswith("Bearer "):
            try:
                user_id = uuid.UUID(decode_access_token(auth[7:])["sub"])
            except (JWTError, ValueError):
                pass

        try:
            async with AsyncSessionLocal() as db:
                db.add(AuditLog(
                    user_id=user_id,
                    action=f"{request.method} {request.url.path}",
                    endpoint=str(request.url),
                    method=request.method,
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                    status_code=response.status_code,
                    request_meta={"duration_ms": elapsed},
                ))
                await db.commit()
        except Exception as exc:
            logger.error("audit_write_failed", error=str(exc))

        return response
