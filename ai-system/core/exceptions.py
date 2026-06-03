"""
Custom exceptions for the AI system.
"""


class AISystemError(Exception):
    """Base exception for the AI system."""
    pass


class FaceDetectionError(AISystemError):
    """Raised when face detection fails."""
    pass


class FaceAlignmentError(AISystemError):
    """Raised when face alignment fails."""
    pass


class EmbeddingError(AISystemError):
    """Raised when embedding extraction fails."""
    pass


class RecognitionError(AISystemError):
    """Raised when face recognition fails."""
    pass


class IndexError(AISystemError):
    """Raised when FAISS index operations fail."""
    pass


class TrackingError(AISystemError):
    """Raised when face tracking fails."""
    pass


class AttendanceError(AISystemError):
    """Raised when attendance logic fails."""
    pass


class TrainingError(AISystemError):
    """Raised when training operations fail."""
    pass


class ImageQualityError(AISystemError):
    """Raised when image quality is insufficient."""
    pass


class ModelLoadError(AISystemError):
    """Raised when model loading fails."""
    pass
