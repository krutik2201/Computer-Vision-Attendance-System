"""
Attendance Decision Engine — business logic for marking attendance.

Handles: duplicate prevention, cooldown windows, confidence validation,
late detection, working-hours enforcement, and attendance state management.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Set

from core.config import AttendanceConfig, get_ai_config
from core.exceptions import AttendanceError
from core.logger import get_logger
from inference.pipeline import RecognitionResult

logger = get_logger("attendance_engine")


@dataclass
class AttendanceEvent:
    """A single attendance event to be persisted."""
    user_id: str
    timestamp: datetime
    status: str               # present | late | absent
    is_late: bool
    confidence: float
    camera_id: Optional[str] = None
    action: str = "check_in"  # check_in | check_out

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "timestamp": self.timestamp.isoformat(),
            "status": self.status,
            "is_late": self.is_late,
            "confidence": round(self.confidence, 2),
            "camera_id": self.camera_id,
            "action": self.action,
        }


@dataclass
class DecisionResult:
    """Result from the attendance decision engine."""
    attendance_marked: bool = False
    event: Optional[AttendanceEvent] = None
    reason: str = ""
    recognition_result: Optional[RecognitionResult] = None

    def to_dict(self) -> dict:
        return {
            "attendance_marked": self.attendance_marked,
            "reason": self.reason,
            "event": self.event.to_dict() if self.event else None,
        }


class AttendanceDecisionEngine:
    """
    Attendance decision engine with duplicate prevention and business rules.
    
    Rules:
    1. One attendance mark per user per day (check-in)
    2. Cooldown between same-person scans (prevent rapid-fire)
    3. Minimum confidence threshold
    4. Working hours enforcement
    5. Late detection based on configurable threshold
    6. Working day validation (Mon-Fri by default)
    
    Usage:
        engine = AttendanceDecisionEngine()
        result = engine.process(recognition_result, camera_id="cam_1")
        if result.attendance_marked:
            # Persist result.event to database
            save_attendance(result.event)
    """

    def __init__(self, config: Optional[AttendanceConfig] = None):
        self.config = config or get_ai_config().attendance
        # In-memory state for cooldown tracking (per session)
        self._last_seen: Dict[str, float] = {}           # user_id → last_timestamp
        self._daily_marked: Dict[str, Set[str]] = {}     # date_str → {user_ids}

    def process(
        self,
        recognition: RecognitionResult,
        camera_id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> DecisionResult:
        """
        Process a recognition result and decide whether to mark attendance.
        
        Args:
            recognition: Result from the face recognition pipeline
            camera_id: Camera that captured the face
            timestamp: Override timestamp (defaults to now)
            
        Returns:
            DecisionResult with attendance event if approved
        """
        now = timestamp or datetime.now(timezone.utc)

        # Rule 0: Must be recognized
        if not recognition.is_recognized or not recognition.user_id:
            return DecisionResult(
                attendance_marked=False,
                reason="Face not recognized",
                recognition_result=recognition,
            )

        user_id = recognition.user_id
        confidence = recognition.confidence

        # Rule 1: Minimum confidence
        if confidence < self.config.require_minimum_confidence * 100:
            return DecisionResult(
                attendance_marked=False,
                reason=f"Confidence {confidence:.1f}% below threshold ({self.config.require_minimum_confidence * 100}%)",
                recognition_result=recognition,
            )

        # Rule 2: Working day check
        if now.weekday() not in self.config.working_days:
            return DecisionResult(
                attendance_marked=False,
                reason="Not a working day",
                recognition_result=recognition,
            )

        # Rule 3: Working hours check
        if not (self.config.start_hour <= now.hour < self.config.end_hour):
            return DecisionResult(
                attendance_marked=False,
                reason=f"Outside working hours ({self.config.start_hour}:00-{self.config.end_hour}:00)",
                recognition_result=recognition,
            )

        # Rule 4: Cooldown check
        last_seen = self._last_seen.get(user_id, 0)
        if time.time() - last_seen < self.config.cooldown_seconds:
            remaining = int(self.config.cooldown_seconds - (time.time() - last_seen))
            return DecisionResult(
                attendance_marked=False,
                reason=f"Cooldown active ({remaining}s remaining)",
                recognition_result=recognition,
            )

        # Rule 5: Daily duplicate check
        date_key = now.strftime("%Y-%m-%d")
        if date_key not in self._daily_marked:
            self._daily_marked[date_key] = set()

        if user_id in self._daily_marked[date_key]:
            return DecisionResult(
                attendance_marked=False,
                reason="Attendance already marked today",
                recognition_result=recognition,
            )

        # All rules passed — determine status
        is_late = False
        status = "present"

        # Late detection
        attendance_start = now.replace(
            hour=self.config.start_hour, minute=0, second=0, microsecond=0
        )
        late_deadline = attendance_start + timedelta(minutes=self.config.late_after_minutes)

        if now > late_deadline:
            is_late = True
            status = "late"

        # Create attendance event
        event = AttendanceEvent(
            user_id=user_id,
            timestamp=now,
            status=status,
            is_late=is_late,
            confidence=confidence,
            camera_id=camera_id,
            action="check_in",
        )

        # Update state
        self._last_seen[user_id] = time.time()
        self._daily_marked[date_key].add(user_id)

        logger.info(
            f"Attendance marked: user={user_id}, status={status}, "
            f"confidence={confidence:.1f}%, camera={camera_id}"
        )

        return DecisionResult(
            attendance_marked=True,
            event=event,
            reason=f"Attendance marked as {status}",
            recognition_result=recognition,
        )

    def process_checkout(
        self,
        recognition: RecognitionResult,
        camera_id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> DecisionResult:
        """Process a check-out event."""
        now = timestamp or datetime.now(timezone.utc)

        if not recognition.is_recognized or not recognition.user_id:
            return DecisionResult(
                attendance_marked=False,
                reason="Face not recognized for checkout",
            )

        date_key = now.strftime("%Y-%m-%d")
        user_id = recognition.user_id

        # Must have checked in today
        if date_key not in self._daily_marked or user_id not in self._daily_marked[date_key]:
            return DecisionResult(
                attendance_marked=False,
                reason="No check-in found for today — cannot check out",
            )

        event = AttendanceEvent(
            user_id=user_id,
            timestamp=now,
            status="present",
            is_late=False,
            confidence=recognition.confidence,
            camera_id=camera_id,
            action="check_out",
        )

        return DecisionResult(
            attendance_marked=True,
            event=event,
            reason="Check-out recorded",
            recognition_result=recognition,
        )

    def get_marked_users(self, date: Optional[str] = None) -> Set[str]:
        """Get set of users who have been marked for a given date."""
        date_key = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return self._daily_marked.get(date_key, set())

    def reset_day(self, date: Optional[str] = None) -> None:
        """Reset daily tracking for a given date."""
        date_key = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._daily_marked.pop(date_key, None)
        self._last_seen.clear()

    def cleanup_old_data(self, days_to_keep: int = 7) -> None:
        """Remove old daily tracking data."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days_to_keep)).strftime("%Y-%m-%d")
        keys_to_remove = [k for k in self._daily_marked if k < cutoff]
        for k in keys_to_remove:
            del self._daily_marked[k]
