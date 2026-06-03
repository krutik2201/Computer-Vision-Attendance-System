"""
Custom exception classes and global FastAPI exception handlers.

Every error response follows a consistent shape:
{
    "success": false,
    "message": "...",
    "error_code": "SOME_CODE"
}
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logger import get_logger

logger = get_logger(__name__)


# ── Custom Exceptions ──────────────────────────────────────────────────────
class AppException(Exception):
    """Base application exception."""
    def __init__(self, message: str, error_code: str, status_code: int = 400):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(message)


class NotFoundException(AppException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} not found", f"{resource.upper()}_NOT_FOUND", 404)


class DuplicateException(AppException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} already exists", f"{resource.upper()}_DUPLICATE", 409)


class AuthenticationError(AppException):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, "AUTH_FAILED", 401)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message, "FORBIDDEN", 403)


class RecognitionError(AppException):
    def __init__(self, message: str = "Face recognition failed"):
        super().__init__(message, "RECOGNITION_ERROR", 422)


class AttendanceError(AppException):
    def __init__(self, message: str):
        super().__init__(message, "ATTENDANCE_ERROR", 409)


# ── Consistent Error Response ──────────────────────────────────────────────
def _error_response(status_code: int, message: str, error_code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message, "error_code": error_code},
    )


# ── Register Handlers ─────────────────────────────────────────────────────
def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        logger.warning("AppException", error_code=exc.error_code, message=exc.message)
        return _error_response(exc.status_code, exc.message, exc.error_code)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return _error_response(exc.status_code, str(exc.detail), "HTTP_ERROR")

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        first = errors[0] if errors else {}
        field = ".".join(str(l) for l in first.get("loc", []))
        msg = f"Validation error on '{field}': {first.get('msg', 'invalid')}"
        return _error_response(422, msg, "VALIDATION_ERROR")

    @app.exception_handler(Exception)
    async def global_handler(request: Request, exc: Exception):
        logger.error("Unhandled exception", path=str(request.url), error=str(exc), exc_info=True)
        return _error_response(500, "Internal server error", "INTERNAL_ERROR")
