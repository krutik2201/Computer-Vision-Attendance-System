"""
Real-Time Stream Processor — live video feed processing for attendance.

Orchestrates: Camera → Frames → Detection → Tracking → Recognition → Attendance
"""
from __future__ import annotations

import time
import threading
from typing import Callable, Dict, List, Optional, Tuple
from queue import Queue

import cv2
import numpy as np

from core.config import get_ai_config
from core.logger import get_logger
from inference.pipeline import FaceRecognitionPipeline, PipelineResult
from inference.attendance_engine import AttendanceDecisionEngine, DecisionResult
from models.tracker.deep_sort import DeepSORTTracker
from embeddings.faiss_index import FAISSIndex

logger = get_logger("stream_processor")


class StreamProcessor:
    """
    Real-time video stream processor for attendance marking.
    
    Processes camera feeds frame-by-frame, runs face detection + recognition,
    tracks individuals with DeepSORT, and marks attendance via the decision engine.
    
    Supports:
    - Multiple camera streams
    - Frame skipping for performance
    - Threaded processing
    - Callback-based event notification
    - Annotated output frames
    
    Usage:
        processor = StreamProcessor(faiss_index)
        processor.on_attendance(callback_fn)
        processor.start_stream("rtsp://camera1:554/stream")
    """

    def __init__(
        self,
        faiss_index: FAISSIndex,
        pipeline: Optional[FaceRecognitionPipeline] = None,
        engine: Optional[AttendanceDecisionEngine] = None,
        tracker: Optional[DeepSORTTracker] = None,
    ):
        config = get_ai_config()
        self.pipeline = pipeline or FaceRecognitionPipeline(faiss_index)
        self.engine = engine or AttendanceDecisionEngine()
        self.tracker = tracker or DeepSORTTracker()

        self._is_running = False
        self._capture = None
        self._frame_skip = 3          # Process every Nth frame
        self._frame_count = 0
        self._fps = 0.0
        self._callbacks: Dict[str, List[Callable]] = {
            "attendance": [],
            "unknown": [],
            "frame": [],
        }

        # Statistics
        self.stats = {
            "frames_processed": 0,
            "faces_detected": 0,
            "attendances_marked": 0,
            "unknown_faces": 0,
            "avg_fps": 0.0,
            "avg_processing_ms": 0.0,
        }

    def on_attendance(self, callback: Callable) -> None:
        """Register callback for attendance events."""
        self._callbacks["attendance"].append(callback)

    def on_unknown(self, callback: Callable) -> None:
        """Register callback for unknown person events."""
        self._callbacks["unknown"].append(callback)

    def on_frame(self, callback: Callable) -> None:
        """Register callback for processed frames (with annotations)."""
        self._callbacks["frame"].append(callback)

    def process_frame(self, frame: np.ndarray, camera_id: Optional[str] = None) -> Tuple[np.ndarray, PipelineResult]:
        """
        Process a single frame: detect → track → recognize → decide.
        
        Args:
            frame: BGR video frame
            camera_id: Camera identifier
            
        Returns:
            (annotated_frame, pipeline_result)
        """
        start = time.perf_counter()

        # Run recognition pipeline
        result = self.pipeline.recognize(frame)
        self.stats["faces_detected"] += result.total_faces

        # Update tracker
        detections = [r.face for r in result.results]
        embeddings = [r.embedding for r in result.results if r.embedding is not None]
        tracks = self.tracker.update(detections, embeddings if embeddings else None)

        # Process attendance decisions
        for rec_result in result.results:
            if rec_result.is_recognized:
                decision = self.engine.process(rec_result, camera_id=camera_id)
                if decision.attendance_marked:
                    self.stats["attendances_marked"] += 1
                    self._emit("attendance", decision)
            elif rec_result.result_type == "unknown":
                self.stats["unknown_faces"] += 1
                self._emit("unknown", rec_result)

        # Annotate frame
        annotated = self._annotate_frame(frame.copy(), result)

        self.stats["frames_processed"] += 1
        elapsed = (time.perf_counter() - start) * 1000
        self.stats["avg_processing_ms"] = (
            self.stats["avg_processing_ms"] * 0.9 + elapsed * 0.1
        )

        self._emit("frame", annotated)
        return annotated, result

    def start_stream(
        self,
        source: str | int = 0,
        camera_id: Optional[str] = None,
        display: bool = False,
    ) -> None:
        """
        Start processing a video stream.
        
        Args:
            source: Camera URL, RTSP URL, video file path, or device index
            camera_id: Camera identifier for attendance logging
            display: Whether to show annotated frames in a window
        """
        self._capture = cv2.VideoCapture(source)
        if not self._capture.isOpened():
            logger.error(f"Failed to open video source: {source}")
            return

        self._is_running = True
        self._frame_count = 0
        logger.info(f"Stream started: source={source}, camera_id={camera_id}")

        try:
            while self._is_running:
                ret, frame = self._capture.read()
                if not ret:
                    logger.warning("Failed to read frame, retrying...")
                    time.sleep(0.1)
                    continue

                self._frame_count += 1

                # Skip frames for performance
                if self._frame_count % self._frame_skip != 0:
                    continue

                fps_start = time.perf_counter()
                annotated, result = self.process_frame(frame, camera_id)
                self._fps = 1.0 / max(time.perf_counter() - fps_start, 1e-6)
                self.stats["avg_fps"] = self.stats["avg_fps"] * 0.9 + self._fps * 0.1

                if display:
                    # Add FPS overlay
                    cv2.putText(
                        annotated, f"FPS: {self._fps:.1f}",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2,
                    )
                    cv2.imshow("CV Attendance", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

        except KeyboardInterrupt:
            logger.info("Stream stopped by user")
        finally:
            self.stop()

    def stop(self) -> None:
        """Stop the stream processor."""
        self._is_running = False
        if self._capture:
            self._capture.release()
        cv2.destroyAllWindows()
        logger.info(f"Stream stopped. Stats: {self.stats}")

    def process_image(self, image: np.ndarray, camera_id: Optional[str] = None) -> PipelineResult:
        """Process a single uploaded image (non-streaming)."""
        _, result = self.process_frame(image, camera_id)
        return result

    def process_batch(self, images: List[np.ndarray], camera_id: Optional[str] = None) -> List[PipelineResult]:
        """Process a batch of images."""
        return [self.process_image(img, camera_id) for img in images]

    def _annotate_frame(self, frame: np.ndarray, result: PipelineResult) -> np.ndarray:
        """Draw detection boxes and labels on the frame."""
        for rec in result.results:
            face = rec.face
            x1, y1, x2, y2 = face.bbox

            if rec.is_recognized:
                color = (0, 200, 0)  # Green for recognized
                label = f"{rec.user_id} ({rec.confidence:.0f}%)"
            elif rec.result_type == "low_confidence":
                color = (0, 200, 255)  # Orange for low confidence
                label = f"Low ({rec.confidence:.0f}%)"
            else:
                color = (0, 0, 255)  # Red for unknown
                label = "Unknown"

            # Draw box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label background
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(
                frame, label,
                (x1 + 2, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1,
            )

        return frame

    def _emit(self, event_type: str, data) -> None:
        """Emit event to registered callbacks."""
        for cb in self._callbacks.get(event_type, []):
            try:
                cb(data)
            except Exception as e:
                logger.error(f"Callback error [{event_type}]: {e}")

    def get_stats(self) -> dict:
        """Get processor statistics."""
        return {**self.stats, "current_fps": round(self._fps, 1)}
