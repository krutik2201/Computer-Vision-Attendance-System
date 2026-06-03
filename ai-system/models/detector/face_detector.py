"""
Face Detection Module — Multi-backend face detection with YOLOv8, RetinaFace, and MediaPipe.

Provides a unified interface for detecting faces in images and video frames
with automatic fallback between detection backends.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np

from core.config import DetectorConfig, get_ai_config
from core.exceptions import FaceDetectionError
from core.logger import get_logger

logger = get_logger("face_detector")


# ── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class FaceDetection:
    """Represents a single detected face."""
    bbox: Tuple[int, int, int, int]          # (x1, y1, x2, y2)
    confidence: float
    landmarks: Optional[np.ndarray] = None   # 5-point landmarks (eyes, nose, mouth)
    face_image: Optional[np.ndarray] = None  # cropped face
    detection_id: int = 0

    @property
    def x1(self) -> int:
        return self.bbox[0]

    @property
    def y1(self) -> int:
        return self.bbox[1]

    @property
    def x2(self) -> int:
        return self.bbox[2]

    @property
    def y2(self) -> int:
        return self.bbox[3]

    @property
    def width(self) -> int:
        return self.x2 - self.x1

    @property
    def height(self) -> int:
        return self.y2 - self.y1

    @property
    def area(self) -> int:
        return self.width * self.height

    @property
    def center(self) -> Tuple[int, int]:
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)

    def to_dict(self) -> dict:
        return {
            "bbox": list(self.bbox),
            "confidence": round(self.confidence, 4),
            "has_landmarks": self.landmarks is not None,
            "area": self.area,
        }


@dataclass
class DetectionResult:
    """Result from face detection on a single image."""
    faces: List[FaceDetection] = field(default_factory=list)
    processing_time_ms: float = 0.0
    image_shape: Tuple[int, int, int] = (0, 0, 0)
    backend_used: str = ""

    @property
    def num_faces(self) -> int:
        return len(self.faces)

    def to_dict(self) -> dict:
        return {
            "faces_detected": self.num_faces,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "backend": self.backend_used,
            "faces": [f.to_dict() for f in self.faces],
        }


# ── Abstract Base ───────────────────────────────────────────────────────────

class BaseFaceDetector(ABC):
    """Abstract base class for face detectors."""

    def __init__(self, config: DetectorConfig):
        self.config = config
        self._is_loaded = False

    @abstractmethod
    def load_model(self) -> None:
        """Load the detection model into memory."""
        ...

    @abstractmethod
    def detect(self, image: np.ndarray) -> List[FaceDetection]:
        """Detect faces in an image."""
        ...

    @property
    def name(self) -> str:
        return self.__class__.__name__


# ── YOLOv8 Face Detector ───────────────────────────────────────────────────

class YOLOv8FaceDetector(BaseFaceDetector):
    """
    YOLOv8-based face detector — fastest and most accurate for multi-face scenarios.
    Uses the ultralytics YOLOv8n-face model.
    """

    def __init__(self, config: DetectorConfig):
        super().__init__(config)
        self._model = None

    def load_model(self) -> None:
        try:
            from ultralytics import YOLO
            self._model = YOLO(self.config.yolo_model_path)
            self._is_loaded = True
            logger.info(f"YOLOv8 face model loaded from {self.config.yolo_model_path}")
        except Exception as e:
            logger.warning(f"Failed to load YOLOv8 model: {e}")
            raise FaceDetectionError(f"YOLOv8 model load failed: {e}")

    def detect(self, image: np.ndarray) -> List[FaceDetection]:
        if not self._is_loaded:
            self.load_model()

        results = self._model(
            image,
            imgsz=self.config.yolo_input_size,
            conf=self.config.confidence_threshold,
            iou=self.config.nms_threshold,
            max_det=self.config.max_faces,
            verbose=False,
        )

        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for i, box in enumerate(boxes):
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                conf = float(box.conf[0])

                # Filter small faces
                if (x2 - x1) < self.config.min_face_size or (y2 - y1) < self.config.min_face_size:
                    continue

                # Extract keypoints if available
                landmarks = None
                if hasattr(result, "keypoints") and result.keypoints is not None:
                    kpts = result.keypoints.xy[i].cpu().numpy()
                    if len(kpts) >= 5:
                        landmarks = kpts[:5]

                detections.append(FaceDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    landmarks=landmarks,
                    detection_id=i,
                ))

        return detections


# ── RetinaFace Detector ─────────────────────────────────────────────────────

class RetinaFaceDetector(BaseFaceDetector):
    """
    RetinaFace detector — excellent landmark detection, good for alignment.
    Uses the retinaface library.
    """

    def __init__(self, config: DetectorConfig):
        super().__init__(config)

    def load_model(self) -> None:
        try:
            from retinaface import RetinaFace as RF
            self._rf = RF
            self._is_loaded = True
            logger.info("RetinaFace model loaded")
        except ImportError:
            logger.warning("retinaface not installed, install via: pip install retinaface")
            raise FaceDetectionError("retinaface package not installed")

    def detect(self, image: np.ndarray) -> List[FaceDetection]:
        if not self._is_loaded:
            self.load_model()

        resp = self._rf.detect_faces(image)
        if not isinstance(resp, dict):
            return []

        detections = []
        for i, (_, face_data) in enumerate(resp.items()):
            area = face_data.get("facial_area", [])
            if len(area) != 4:
                continue

            x1, y1, x2, y2 = map(int, area)
            conf = float(face_data.get("score", 0.0))

            if conf < self.config.confidence_threshold:
                continue
            if (x2 - x1) < self.config.min_face_size or (y2 - y1) < self.config.min_face_size:
                continue

            # Extract 5-point landmarks
            landmarks_dict = face_data.get("landmarks", {})
            landmarks = None
            if landmarks_dict:
                pts = [
                    landmarks_dict.get("left_eye", [0, 0]),
                    landmarks_dict.get("right_eye", [0, 0]),
                    landmarks_dict.get("nose", [0, 0]),
                    landmarks_dict.get("mouth_left", [0, 0]),
                    landmarks_dict.get("mouth_right", [0, 0]),
                ]
                landmarks = np.array(pts, dtype=np.float32)

            detections.append(FaceDetection(
                bbox=(x1, y1, x2, y2),
                confidence=conf,
                landmarks=landmarks,
                detection_id=i,
            ))

        return detections


# ── MediaPipe Detector ───────────────────────────────────────────────────────

class MediaPipeDetector(BaseFaceDetector):
    """
    MediaPipe face detection — lightweight, great for CPU-only deployment.
    """

    def __init__(self, config: DetectorConfig):
        super().__init__(config)
        self._detector = None

    def load_model(self) -> None:
        try:
            import mediapipe as mp
            self._mp_face = mp.solutions.face_detection
            self._detector = self._mp_face.FaceDetection(
                model_selection=1,  # 0=short-range, 1=full-range
                min_detection_confidence=self.config.confidence_threshold,
            )
            self._is_loaded = True
            logger.info("MediaPipe face detector loaded")
        except ImportError:
            raise FaceDetectionError("mediapipe not installed")

    def detect(self, image: np.ndarray) -> List[FaceDetection]:
        if not self._is_loaded:
            self.load_model()

        h, w = image.shape[:2]
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self._detector.process(rgb)

        detections = []
        if results.detections:
            for i, det in enumerate(results.detections):
                bb = det.location_data.relative_bounding_box
                x1 = max(0, int(bb.xmin * w))
                y1 = max(0, int(bb.ymin * h))
                x2 = min(w, int((bb.xmin + bb.width) * w))
                y2 = min(h, int((bb.ymin + bb.height) * h))
                conf = float(det.score[0]) if det.score else 0.0

                if (x2 - x1) < self.config.min_face_size or (y2 - y1) < self.config.min_face_size:
                    continue

                # Extract key points
                landmarks = None
                kps = det.location_data.relative_keypoints
                if kps and len(kps) >= 4:
                    pts = [(int(kp.x * w), int(kp.y * h)) for kp in kps[:5]]
                    landmarks = np.array(pts, dtype=np.float32)

                detections.append(FaceDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    landmarks=landmarks,
                    detection_id=i,
                ))

        return detections


# ── Unified Face Detector ────────────────────────────────────────────────────

class FaceDetector:
    """
    Unified face detector with automatic backend selection and fallback.
    
    Usage:
        detector = FaceDetector()
        result = detector.detect(image)
        for face in result.faces:
            print(face.bbox, face.confidence)
    """

    BACKENDS = {
        "yolov8": YOLOv8FaceDetector,
        "retinaface": RetinaFaceDetector,
        "mediapipe": MediaPipeDetector,
    }

    def __init__(self, config: Optional[DetectorConfig] = None):
        self.config = config or get_ai_config().detector
        self._primary: Optional[BaseFaceDetector] = None
        self._fallback: Optional[BaseFaceDetector] = None
        self._initialize()

    def _initialize(self) -> None:
        """Initialize primary and fallback detectors."""
        # Primary
        primary_cls = self.BACKENDS.get(self.config.primary_backend)
        if primary_cls:
            try:
                self._primary = primary_cls(self.config)
                self._primary.load_model()
            except Exception as e:
                logger.warning(f"Primary detector ({self.config.primary_backend}) failed: {e}")
                self._primary = None

        # Fallback
        fallback_cls = self.BACKENDS.get(self.config.fallback_backend)
        if fallback_cls and self.config.fallback_backend != self.config.primary_backend:
            try:
                self._fallback = fallback_cls(self.config)
                self._fallback.load_model()
            except Exception as e:
                logger.warning(f"Fallback detector ({self.config.fallback_backend}) failed: {e}")

        if not self._primary and not self._fallback:
            # Last resort: try mediapipe
            try:
                self._primary = MediaPipeDetector(self.config)
                self._primary.load_model()
                logger.info("Using MediaPipe as last-resort detector")
            except Exception:
                raise FaceDetectionError("No face detection backend available")

    def detect(self, image: np.ndarray) -> DetectionResult:
        """
        Detect faces in an image with automatic fallback.
        
        Args:
            image: BGR numpy array (OpenCV format)
            
        Returns:
            DetectionResult with detected faces and metadata
        """
        if image is None or image.size == 0:
            raise FaceDetectionError("Empty or null image provided")

        start = time.perf_counter()
        backend_used = ""
        faces = []

        # Try primary detector
        if self._primary:
            try:
                faces = self._primary.detect(image)
                backend_used = self._primary.name
            except Exception as e:
                logger.warning(f"Primary detection failed: {e}")
                faces = []

        # Fallback if primary returned nothing or failed
        if not faces and self._fallback:
            try:
                faces = self._fallback.detect(image)
                backend_used = f"{self._fallback.name} (fallback)"
            except Exception as e:
                logger.warning(f"Fallback detection failed: {e}")

        # Sort by area (largest first — typically the most prominent face)
        faces.sort(key=lambda f: f.area, reverse=True)

        # Limit max faces
        faces = faces[: self.config.max_faces]

        # Crop face images
        for face in faces:
            x1, y1, x2, y2 = face.bbox
            # Add margin
            h, w = image.shape[:2]
            margin_x = int((x2 - x1) * self.config.min_face_size * 0.01)
            margin_y = int((y2 - y1) * self.config.min_face_size * 0.01)
            cx1 = max(0, x1 - margin_x)
            cy1 = max(0, y1 - margin_y)
            cx2 = min(w, x2 + margin_x)
            cy2 = min(h, y2 + margin_y)
            face.face_image = image[cy1:cy2, cx1:cx2].copy()

        elapsed_ms = (time.perf_counter() - start) * 1000

        return DetectionResult(
            faces=faces,
            processing_time_ms=elapsed_ms,
            image_shape=image.shape,
            backend_used=backend_used,
        )

    def detect_single(self, image: np.ndarray) -> Optional[FaceDetection]:
        """Detect the largest/most prominent face in an image."""
        result = self.detect(image)
        return result.faces[0] if result.faces else None

    def detect_multiple(self, image: np.ndarray, min_faces: int = 1) -> DetectionResult:
        """Detect multiple faces with a minimum count requirement."""
        result = self.detect(image)
        if result.num_faces < min_faces:
            raise FaceDetectionError(
                f"Expected at least {min_faces} faces, found {result.num_faces}"
            )
        return result
