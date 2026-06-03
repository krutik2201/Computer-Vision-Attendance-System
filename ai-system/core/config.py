"""
AI System Configuration — central settings for all ML components.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class DetectorConfig:
    """Face detection configuration."""
    # Primary detector
    primary_backend: str = "yolov8"       # yolov8 | retinaface | mediapipe
    fallback_backend: str = "mediapipe"   # fallback if primary fails
    confidence_threshold: float = 0.7
    nms_threshold: float = 0.4
    min_face_size: int = 40               # minimum face dimension in pixels
    max_faces: int = 50                   # max faces per frame
    # YOLOv8 specific
    yolo_model_path: str = "models/weights/yolov8n-face.pt"
    yolo_input_size: int = 640


@dataclass
class AlignmentConfig:
    """Face alignment configuration."""
    target_size: tuple = (160, 160)       # FaceNet input size
    arcface_target_size: tuple = (112, 112)
    margin: float = 0.2                   # face crop margin
    use_landmark_alignment: bool = True


@dataclass
class EmbeddingConfig:
    """Embedding extraction configuration."""
    model: str = "facenet512"             # facenet512 | arcface
    embedding_dim: int = 512
    batch_size: int = 32
    device: str = "cpu"                   # cpu | cuda | mps
    # FaceNet
    facenet_model_path: str = "models/weights/facenet512.onnx"
    # ArcFace
    arcface_model_path: str = "models/weights/arcface_r100.onnx"
    arcface_embedding_dim: int = 512


@dataclass
class FAISSConfig:
    """FAISS index configuration."""
    index_type: str = "IVFFlat"           # Flat | IVFFlat | IVFPQ
    nprobe: int = 10                      # number of clusters to search
    nlist: int = 100                      # number of Voronoi cells
    index_path: str = "embeddings/faiss_index.bin"
    metadata_path: str = "embeddings/metadata.json"
    use_gpu: bool = False


@dataclass
class RecognitionConfig:
    """Face recognition configuration."""
    similarity_metric: str = "cosine"     # cosine | euclidean
    recognition_threshold: float = 0.6    # cosine distance threshold
    verification_threshold: float = 0.5
    unknown_threshold: float = 0.8        # above this = definitely unknown
    top_k: int = 5                        # return top-K matches
    min_confidence_for_attendance: float = 0.85


@dataclass
class TrackerConfig:
    """Object tracking configuration."""
    algorithm: str = "deepsort"           # deepsort | bytetrack
    max_age: int = 30                     # frames to keep lost track
    min_hits: int = 3                     # min detections before confirmed
    iou_threshold: float = 0.3
    max_cosine_distance: float = 0.4
    nn_budget: int = 100


@dataclass
class AttendanceConfig:
    """Attendance decision engine configuration."""
    start_hour: int = 8
    end_hour: int = 18
    late_after_minutes: int = 15
    cooldown_seconds: int = 300           # min seconds between same-person scans
    require_minimum_confidence: float = 0.85
    max_attempts_per_session: int = 3
    working_days: List[int] = field(default_factory=lambda: [0, 1, 2, 3, 4])  # Mon-Fri


@dataclass
class TrainingConfig:
    """Training pipeline configuration."""
    learning_rate: float = 1e-4
    epochs: int = 50
    batch_size: int = 32
    weight_decay: float = 5e-4
    warmup_epochs: int = 5
    scheduler: str = "cosine"             # cosine | step | plateau
    early_stopping_patience: int = 10
    mixed_precision: bool = True
    num_workers: int = 4
    checkpoint_dir: str = "models/checkpoints"
    # Augmentation
    augmentation_probability: float = 0.5


@dataclass
class MonitoringConfig:
    """Model monitoring configuration."""
    enable_prometheus: bool = True
    prometheus_port: int = 8001
    log_predictions: bool = True
    drift_check_interval: int = 3600      # seconds
    confidence_alert_threshold: float = 0.7


@dataclass
class AISystemConfig:
    """Master configuration for the entire AI system."""
    # Sub-configs
    detector: DetectorConfig = field(default_factory=DetectorConfig)
    alignment: AlignmentConfig = field(default_factory=AlignmentConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    faiss: FAISSConfig = field(default_factory=FAISSConfig)
    recognition: RecognitionConfig = field(default_factory=RecognitionConfig)
    tracker: TrackerConfig = field(default_factory=TrackerConfig)
    attendance: AttendanceConfig = field(default_factory=AttendanceConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)

    # Paths
    base_dir: str = ""
    models_dir: str = "models/weights"
    data_dir: str = "datasets"
    output_dir: str = "output"
    logs_dir: str = "logs"

    # Runtime
    device: str = "cpu"
    num_threads: int = 4
    log_level: str = "INFO"
    debug: bool = False

    def __post_init__(self):
        if not self.base_dir:
            self.base_dir = str(Path(__file__).parent.parent)
        # Resolve relative paths
        base = Path(self.base_dir)
        self.models_dir = str(base / self.models_dir)
        self.data_dir = str(base / self.data_dir)
        self.output_dir = str(base / self.output_dir)
        self.logs_dir = str(base / self.logs_dir)
        # Propagate device
        self.embedding.device = self.device
        self.faiss.use_gpu = (self.device == "cuda")

    @classmethod
    def from_env(cls) -> "AISystemConfig":
        """Create config from environment variables."""
        return cls(
            device=os.getenv("AI_DEVICE", "cpu"),
            debug=os.getenv("AI_DEBUG", "false").lower() == "true",
            log_level=os.getenv("AI_LOG_LEVEL", "INFO"),
            detector=DetectorConfig(
                confidence_threshold=float(os.getenv("FACE_DETECTION_CONFIDENCE", "0.7")),
            ),
            recognition=RecognitionConfig(
                recognition_threshold=float(os.getenv("FACE_RECOGNITION_THRESHOLD", "0.6")),
            ),
            attendance=AttendanceConfig(
                start_hour=int(os.getenv("ATTENDANCE_START_HOUR", "8")),
                end_hour=int(os.getenv("ATTENDANCE_END_HOUR", "18")),
                late_after_minutes=int(os.getenv("ATTENDANCE_LATE_AFTER_MINUTES", "15")),
            ),
        )


# Singleton
_config: Optional[AISystemConfig] = None


def get_ai_config() -> AISystemConfig:
    global _config
    if _config is None:
        _config = AISystemConfig.from_env()
    return _config


def set_ai_config(config: AISystemConfig) -> None:
    global _config
    _config = config
