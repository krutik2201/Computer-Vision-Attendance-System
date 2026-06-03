"""
Face Recognition Pipeline — end-to-end face recognition from raw image to identity.

Orchestrates: Detection → Alignment → Embedding → Matching → Result
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.config import get_ai_config, RecognitionConfig
from core.exceptions import RecognitionError
from core.logger import get_logger
from models.detector.face_detector import FaceDetector, FaceDetection, DetectionResult
from models.detector.face_aligner import FaceAligner
from models.facenet.embedder import FaceNetEmbedder
from embeddings.faiss_index import FAISSIndex, SearchResult

logger = get_logger("recognition_pipeline")


@dataclass
class RecognitionResult:
    """Result for a single recognized face."""
    face: FaceDetection
    user_id: Optional[str] = None
    confidence: float = 0.0
    is_recognized: bool = False
    result_type: str = "unknown"         # identified | unknown | low_confidence
    top_matches: List[SearchResult] = field(default_factory=list)
    embedding: Optional[np.ndarray] = None

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "confidence": round(self.confidence, 4),
            "is_recognized": self.is_recognized,
            "result_type": self.result_type,
            "bbox": list(self.face.bbox),
            "detection_confidence": round(self.face.confidence, 4),
            "top_matches": [
                {"user_id": m.user_id, "similarity": round(m.similarity, 4)}
                for m in self.top_matches[:3]
            ],
        }


@dataclass
class PipelineResult:
    """Complete result from the recognition pipeline."""
    results: List[RecognitionResult] = field(default_factory=list)
    total_faces: int = 0
    recognized_count: int = 0
    unknown_count: int = 0
    processing_time_ms: float = 0.0
    detection_time_ms: float = 0.0
    embedding_time_ms: float = 0.0
    matching_time_ms: float = 0.0

    def to_dict(self) -> dict:
        return {
            "total_faces": self.total_faces,
            "recognized": self.recognized_count,
            "unknown": self.unknown_count,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "timings": {
                "detection_ms": round(self.detection_time_ms, 2),
                "embedding_ms": round(self.embedding_time_ms, 2),
                "matching_ms": round(self.matching_time_ms, 2),
            },
            "results": [r.to_dict() for r in self.results],
        }


class FaceRecognitionPipeline:
    """
    End-to-end face recognition pipeline.
    
    Pipeline stages:
    1. Face Detection (YOLOv8 / RetinaFace / MediaPipe)
    2. Face Alignment (landmark-based affine transform)
    3. Embedding Extraction (FaceNet512 / ArcFace)
    4. Similarity Search (FAISS)
    5. Identity Decision (threshold-based)
    
    Usage:
        pipeline = FaceRecognitionPipeline(faiss_index)
        result = pipeline.recognize(image)
        for r in result.results:
            if r.is_recognized:
                print(f"Found: {r.user_id} ({r.confidence:.1f}%)")
    """

    def __init__(
        self,
        faiss_index: FAISSIndex,
        config: Optional[RecognitionConfig] = None,
        detector: Optional[FaceDetector] = None,
        aligner: Optional[FaceAligner] = None,
        embedder: Optional[FaceNetEmbedder] = None,
    ):
        self.config = config or get_ai_config().recognition
        self.faiss_index = faiss_index
        self.detector = detector or FaceDetector()
        self.aligner = aligner or FaceAligner()
        self.embedder = embedder or FaceNetEmbedder()
        self.embedder.load_model()

    def recognize(self, image: np.ndarray) -> PipelineResult:
        """
        Run full recognition pipeline on an image.
        
        Args:
            image: BGR input image (from camera or upload)
            
        Returns:
            PipelineResult with all recognized/unknown faces
        """
        start = time.perf_counter()
        pipeline_result = PipelineResult()

        # Stage 1: Detection
        t0 = time.perf_counter()
        detection = self.detector.detect(image)
        pipeline_result.detection_time_ms = (time.perf_counter() - t0) * 1000
        pipeline_result.total_faces = detection.num_faces

        if detection.num_faces == 0:
            pipeline_result.processing_time_ms = (time.perf_counter() - start) * 1000
            return pipeline_result

        # Stage 2: Alignment + Embedding (batch)
        t1 = time.perf_counter()
        aligned_faces = []
        valid_faces = []

        for face in detection.faces:
            try:
                if face.landmarks is not None:
                    aligned = self.aligner.align_for_facenet(image, landmarks=face.landmarks)
                elif face.face_image is not None:
                    aligned = self.aligner.align_for_facenet(
                        image, bbox=face.bbox
                    )
                else:
                    aligned = self.aligner.align_for_facenet(
                        image, bbox=face.bbox
                    )
                aligned_faces.append(aligned)
                valid_faces.append(face)
            except Exception as e:
                logger.warning(f"Alignment failed for face {face.detection_id}: {e}")

        if not aligned_faces:
            pipeline_result.processing_time_ms = (time.perf_counter() - start) * 1000
            return pipeline_result

        # Batch embedding extraction
        embeddings = self.embedder.extract_batch(aligned_faces)
        pipeline_result.embedding_time_ms = (time.perf_counter() - t1) * 1000

        # Stage 3: Matching
        t2 = time.perf_counter()
        for face, embedding in zip(valid_faces, embeddings):
            result = self._match_face(face, embedding)
            pipeline_result.results.append(result)
            if result.is_recognized:
                pipeline_result.recognized_count += 1
            else:
                pipeline_result.unknown_count += 1

        pipeline_result.matching_time_ms = (time.perf_counter() - t2) * 1000
        pipeline_result.processing_time_ms = (time.perf_counter() - start) * 1000

        return pipeline_result

    def recognize_single(self, image: np.ndarray) -> Optional[RecognitionResult]:
        """Recognize the single most prominent face."""
        result = self.recognize(image)
        return result.results[0] if result.results else None

    def verify(self, image: np.ndarray, user_id: str, user_embedding: np.ndarray) -> Tuple[bool, float]:
        """
        1:1 verification — does the face in the image match the given user?
        
        Args:
            image: Face image
            user_id: User to verify against
            user_embedding: Known embedding for the user
            
        Returns:
            (is_match, confidence_percentage)
        """
        face = self.detector.detect_single(image)
        if not face:
            return False, 0.0

        try:
            if face.landmarks is not None:
                aligned = self.aligner.align_for_facenet(image, landmarks=face.landmarks)
            else:
                aligned = self.aligner.align_for_facenet(image, bbox=face.bbox)

            query_emb = self.embedder.extract(aligned)
            similarity = float(np.dot(query_emb, user_embedding))
            confidence = max(0.0, similarity) * 100

            is_match = similarity >= (1.0 - self.config.verification_threshold)
            return is_match, confidence

        except Exception as e:
            logger.warning(f"Verification failed: {e}")
            return False, 0.0

    def register_face(self, user_id: str, image: np.ndarray, metadata: Optional[Dict] = None) -> Tuple[np.ndarray, float]:
        """
        Register a face: detect → align → embed → index.
        
        Returns:
            (embedding_vector, detection_confidence)
        """
        face = self.detector.detect_single(image)
        if not face:
            raise RecognitionError("No face detected in registration image")

        if face.landmarks is not None:
            aligned = self.aligner.align_for_facenet(image, landmarks=face.landmarks)
        else:
            aligned = self.aligner.align_for_facenet(image, bbox=face.bbox)

        embedding = self.embedder.extract(aligned)
        self.faiss_index.add(user_id, embedding, metadata=metadata)

        logger.info(f"Face registered for user={user_id}, confidence={face.confidence:.3f}")
        return embedding, face.confidence

    def _match_face(self, face: FaceDetection, embedding: np.ndarray) -> RecognitionResult:
        """Match a single face embedding against the FAISS index."""
        results = self.faiss_index.search(embedding, top_k=self.config.top_k)

        if not results:
            return RecognitionResult(
                face=face, result_type="unknown", embedding=embedding
            )

        best = results[0]
        threshold = 1.0 - self.config.recognition_threshold  # Convert distance to similarity threshold

        if best.similarity >= threshold:
            confidence = max(0.0, best.similarity) * 100
            if confidence >= self.config.min_confidence_for_attendance * 100:
                return RecognitionResult(
                    face=face,
                    user_id=best.user_id,
                    confidence=confidence,
                    is_recognized=True,
                    result_type="identified",
                    top_matches=results,
                    embedding=embedding,
                )
            else:
                return RecognitionResult(
                    face=face,
                    user_id=best.user_id,
                    confidence=confidence,
                    is_recognized=False,
                    result_type="low_confidence",
                    top_matches=results,
                    embedding=embedding,
                )
        else:
            return RecognitionResult(
                face=face,
                result_type="unknown",
                confidence=max(0.0, best.similarity) * 100,
                top_matches=results,
                embedding=embedding,
            )
