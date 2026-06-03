"""
FaceNet512 Embedding Extractor — generates 512-dim face embeddings.

Supports both DeepFace-based extraction and direct ONNX inference
for production-grade performance.
"""
from __future__ import annotations

import time
from typing import List, Optional, Tuple

import cv2
import numpy as np

from core.config import EmbeddingConfig, get_ai_config
from core.exceptions import EmbeddingError, ModelLoadError
from core.logger import get_logger

logger = get_logger("facenet")


class FaceNetEmbedder:
    """
    FaceNet512 embedding extractor.
    
    Extracts 512-dimensional face embeddings using the FaceNet model.
    Supports batch processing for multi-face scenarios.
    
    Usage:
        embedder = FaceNetEmbedder()
        embedding = embedder.extract(aligned_face)
        batch_embeddings = embedder.extract_batch([face1, face2, face3])
    """

    def __init__(self, config: Optional[EmbeddingConfig] = None):
        self.config = config or get_ai_config().embedding
        self._model = None
        self._deepface_model = None
        self._is_loaded = False
        self.embedding_dim = 512

    def load_model(self) -> None:
        """Load FaceNet model — tries ONNX first, falls back to DeepFace."""
        if self._is_loaded:
            return

        # Try ONNX runtime first (fastest)
        try:
            self._load_onnx()
            self._is_loaded = True
            logger.info("FaceNet512 loaded via ONNX Runtime")
            return
        except Exception as e:
            logger.warning(f"ONNX loading failed: {e}, trying DeepFace fallback")

        # Fallback to DeepFace
        try:
            self._load_deepface()
            self._is_loaded = True
            logger.info("FaceNet512 loaded via DeepFace")
        except Exception as e:
            raise ModelLoadError(f"Failed to load FaceNet model: {e}")

    def _load_onnx(self) -> None:
        """Load ONNX model for fast inference."""
        import onnxruntime as ort
        import os

        model_path = self.config.facenet_model_path
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"ONNX model not found: {model_path}")

        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] \
            if self.config.device == "cuda" else ["CPUExecutionProvider"]
        self._model = ort.InferenceSession(model_path, providers=providers)

    def _load_deepface(self) -> None:
        """Load model via DeepFace (downloads automatically)."""
        from deepface import DeepFace
        # Trigger model download/cache by running a dummy extraction
        dummy = np.zeros((160, 160, 3), dtype=np.uint8)
        try:
            DeepFace.represent(
                dummy, model_name="Facenet512",
                enforce_detection=False, detector_backend="skip"
            )
        except Exception:
            pass  # Model gets cached even if dummy fails
        self._deepface_model = DeepFace

    def extract(self, face_image: np.ndarray) -> np.ndarray:
        """
        Extract embedding from a single aligned face image.
        
        Args:
            face_image: BGR aligned face image (any size, will be resized)
            
        Returns:
            L2-normalized 512-dim embedding vector
        """
        if not self._is_loaded:
            self.load_model()

        if self._model is not None:
            return self._extract_onnx(face_image)
        else:
            return self._extract_deepface(face_image)

    def _extract_onnx(self, face_image: np.ndarray) -> np.ndarray:
        """ONNX inference path."""
        # Preprocess
        img = cv2.resize(face_image, (160, 160))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.astype(np.float32)
        img = (img - 127.5) / 128.0  # FaceNet-style normalization
        img = np.expand_dims(np.transpose(img, (2, 0, 1)), axis=0)  # NCHW

        input_name = self._model.get_inputs()[0].name
        output_name = self._model.get_outputs()[0].name
        embedding = self._model.run([output_name], {input_name: img})[0][0]

        # L2 normalize
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        return embedding.astype(np.float32)

    def _extract_deepface(self, face_image: np.ndarray) -> np.ndarray:
        """DeepFace inference path."""
        try:
            results = self._deepface_model.represent(
                face_image, model_name="Facenet512",
                enforce_detection=False, detector_backend="skip",
            )
            if not results:
                raise EmbeddingError("No embedding generated")
            embedding = np.array(results[0]["embedding"], dtype=np.float32)
            # L2 normalize
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            return embedding
        except Exception as e:
            raise EmbeddingError(f"FaceNet embedding extraction failed: {e}")

    def extract_batch(self, face_images: List[np.ndarray]) -> np.ndarray:
        """
        Extract embeddings from a batch of aligned face images.
        
        Args:
            face_images: List of BGR face images
            
        Returns:
            Array of shape (N, 512) with L2-normalized embeddings
        """
        if not self._is_loaded:
            self.load_model()

        if not face_images:
            return np.empty((0, self.embedding_dim), dtype=np.float32)

        # ONNX batch processing
        if self._model is not None:
            batch = []
            for img in face_images:
                processed = cv2.resize(img, (160, 160))
                processed = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)
                processed = (processed.astype(np.float32) - 127.5) / 128.0
                processed = np.transpose(processed, (2, 0, 1))
                batch.append(processed)

            batch_arr = np.array(batch, dtype=np.float32)
            input_name = self._model.get_inputs()[0].name
            output_name = self._model.get_outputs()[0].name

            # Process in chunks
            all_embeddings = []
            for i in range(0, len(batch_arr), self.config.batch_size):
                chunk = batch_arr[i: i + self.config.batch_size]
                embs = self._model.run([output_name], {input_name: chunk})[0]
                all_embeddings.append(embs)

            embeddings = np.vstack(all_embeddings)
        else:
            # Sequential DeepFace
            embeddings = np.array([self.extract(img) for img in face_images])

        # L2 normalize all
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        embeddings = embeddings / norms

        return embeddings.astype(np.float32)

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings."""
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))

    @staticmethod
    def cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine distance between two embeddings."""
        return 1.0 - FaceNetEmbedder.cosine_similarity(a, b)
