"""
ArcFace Embedding Extractor — generates high-quality face embeddings using
the ArcFace (Additive Angular Margin) architecture.

ArcFace provides superior inter-class separability compared to FaceNet,
making it ideal for large-scale face recognition deployments.
"""
from __future__ import annotations

from typing import List, Optional

import cv2
import numpy as np

from core.config import EmbeddingConfig, get_ai_config
from core.exceptions import EmbeddingError, ModelLoadError
from core.logger import get_logger

logger = get_logger("arcface")


class ArcFaceEmbedder:
    """
    ArcFace embedding extractor using ONNX Runtime or InsightFace.
    
    Features:
    - 512-dim normalized embeddings
    - Batch inference support
    - ONNX and InsightFace backends
    - GPU acceleration via CUDA provider
    
    Usage:
        embedder = ArcFaceEmbedder()
        embedding = embedder.extract(aligned_face_112x112)
    """

    def __init__(self, config: Optional[EmbeddingConfig] = None):
        self.config = config or get_ai_config().embedding
        self._model = None
        self._insightface_model = None
        self._is_loaded = False
        self.embedding_dim = self.config.arcface_embedding_dim

    def load_model(self) -> None:
        """Load ArcFace model."""
        if self._is_loaded:
            return

        # Try ONNX Runtime first
        try:
            self._load_onnx()
            self._is_loaded = True
            logger.info("ArcFace loaded via ONNX Runtime")
            return
        except Exception as e:
            logger.warning(f"ArcFace ONNX failed: {e}, trying InsightFace")

        # Fallback to InsightFace
        try:
            self._load_insightface()
            self._is_loaded = True
            logger.info("ArcFace loaded via InsightFace")
        except Exception as e:
            raise ModelLoadError(f"Failed to load ArcFace: {e}")

    def _load_onnx(self) -> None:
        import onnxruntime as ort
        import os

        model_path = self.config.arcface_model_path
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"ArcFace ONNX model not found: {model_path}")

        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] \
            if self.config.device == "cuda" else ["CPUExecutionProvider"]
        self._model = ort.InferenceSession(model_path, providers=providers)

    def _load_insightface(self) -> None:
        try:
            import insightface
            from insightface.app import FaceAnalysis
            self._insightface_model = FaceAnalysis(
                name="buffalo_l", providers=["CPUExecutionProvider"]
            )
            self._insightface_model.prepare(ctx_id=0 if self.config.device == "cuda" else -1)
        except ImportError:
            raise ModelLoadError("insightface not installed")

    def extract(self, face_image: np.ndarray) -> np.ndarray:
        """
        Extract 512-dim embedding from an aligned face (112x112 preferred).
        
        Args:
            face_image: BGR face image
            
        Returns:
            L2-normalized 512-dim embedding
        """
        if not self._is_loaded:
            self.load_model()

        if self._model is not None:
            return self._extract_onnx(face_image)
        elif self._insightface_model is not None:
            return self._extract_insightface(face_image)
        else:
            raise EmbeddingError("No ArcFace model loaded")

    def _extract_onnx(self, face_image: np.ndarray) -> np.ndarray:
        """ONNX Runtime inference."""
        img = cv2.resize(face_image, (112, 112))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = np.transpose(img.astype(np.float32), (2, 0, 1))
        img = (img - 127.5) / 127.5  # ArcFace normalization
        img = np.expand_dims(img, axis=0)

        input_name = self._model.get_inputs()[0].name
        output_name = self._model.get_outputs()[0].name
        embedding = self._model.run([output_name], {input_name: img})[0][0]

        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        return embedding.astype(np.float32)

    def _extract_insightface(self, face_image: np.ndarray) -> np.ndarray:
        """InsightFace extraction."""
        faces = self._insightface_model.get(face_image)
        if not faces:
            raise EmbeddingError("InsightFace: No face detected")
        embedding = faces[0].embedding
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        return embedding.astype(np.float32)

    def extract_batch(self, face_images: List[np.ndarray]) -> np.ndarray:
        """Extract embeddings for a batch of aligned faces."""
        if not self._is_loaded:
            self.load_model()

        if not face_images:
            return np.empty((0, self.embedding_dim), dtype=np.float32)

        if self._model is not None:
            # ONNX batch
            batch = []
            for img in face_images:
                processed = cv2.resize(img, (112, 112))
                processed = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)
                processed = np.transpose(processed.astype(np.float32), (2, 0, 1))
                processed = (processed - 127.5) / 127.5
                batch.append(processed)

            batch_arr = np.array(batch, dtype=np.float32)
            input_name = self._model.get_inputs()[0].name
            output_name = self._model.get_outputs()[0].name

            all_embeddings = []
            bs = self.config.batch_size
            for i in range(0, len(batch_arr), bs):
                chunk = batch_arr[i: i + bs]
                embs = self._model.run([output_name], {input_name: chunk})[0]
                all_embeddings.append(embs)

            embeddings = np.vstack(all_embeddings)
        else:
            embeddings = np.array([self.extract(img) for img in face_images])

        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        embeddings = embeddings / norms
        return embeddings.astype(np.float32)

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))
