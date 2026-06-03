"""
Enumerations and constants used throughout the application.
"""
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"


class CameraStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


class RecognitionResult(str, Enum):
    IDENTIFIED = "identified"
    UNKNOWN = "unknown"
    LOW_CONFIDENCE = "low_confidence"
    SPOOFED = "spoofed"


class ReportFormat(str, Enum):
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"


class AuditAction(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    UPDATE_PROFILE = "update_profile"
    DELETE_USER = "delete_user"
    REGISTER_FACE = "register_face"
    MARK_ATTENDANCE = "mark_attendance"
    CREATE_CAMERA = "create_camera"
    GENERATE_REPORT = "generate_report"
    PASSWORD_RESET = "password_reset"
    FAILED_LOGIN = "failed_login"


# Pagination defaults
PAGE_SIZE_DEFAULT = 20
PAGE_SIZE_MAX = 100

# Cache TTLs (seconds)
CACHE_TTL_SHORT = 60
CACHE_TTL_MEDIUM = 300
CACHE_TTL_LONG = 3600
