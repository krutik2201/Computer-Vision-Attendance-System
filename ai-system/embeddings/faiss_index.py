"""
FAISS Embedding Database — high-performance vector similarity search.

Replaces brute-force cosine scan with FAISS indexing for sub-millisecond
1:N face matching, enabling real-time recognition at scale (10K+ faces).
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.config import FAISSConfig, get_ai_config
from core.exceptions import IndexError
from core.logger import get_logger

logger = get_logger("faiss_index")


@dataclass
class SearchResult:
    """Single search result from FAISS."""
    user_id: str
    distance: float
    similarity: float    # 1 - distance for cosine
    metadata: Dict = field(default_factory=dict)


class FAISSIndex:
    """
    FAISS-based face embedding index for fast similarity search.
    
    Supports:
    - Flat (exact) and IVF (approximate) index types
    - Add, remove, update operations
    - Persistent storage (save/load)
    - Thread-safe operations
    - GPU acceleration (optional)
    
    Usage:
        index = FAISSIndex()
        index.add("user_123", embedding_vector)
        results = index.search(query_embedding, top_k=5)
    """

    def __init__(self, config: Optional[FAISSConfig] = None, embedding_dim: int = 512):
        self.config = config or get_ai_config().faiss
        self.dim = embedding_dim
        self._index = None
        self._metadata: Dict[int, Dict] = {}   # faiss_id → metadata
        self._user_to_ids: Dict[str, List[int]] = {}  # user_id → [faiss_ids]
        self._next_id: int = 0
        self._lock = Lock()
        self._is_built = False

    def build(self, rebuild: bool = False) -> None:
        """Build or rebuild the FAISS index."""
        import faiss

        if self._is_built and not rebuild:
            return

        with self._lock:
            if self.config.index_type == "Flat":
                # Exact search — best for < 10K vectors
                self._index = faiss.IndexFlatIP(self.dim)  # Inner Product (cosine on L2-normed)
            elif self.config.index_type == "IVFFlat":
                # Approximate — good for 10K–1M vectors
                quantizer = faiss.IndexFlatIP(self.dim)
                nlist = min(self.config.nlist, max(1, self._next_id // 10))
                nlist = max(1, nlist)
                self._index = faiss.IndexIVFFlat(quantizer, self.dim, nlist, faiss.METRIC_INNER_PRODUCT)
            elif self.config.index_type == "IVFPQ":
                # Compressed approximate — for > 1M vectors
                quantizer = faiss.IndexFlatIP(self.dim)
                nlist = min(self.config.nlist, max(1, self._next_id // 10))
                nlist = max(1, nlist)
                m = 64  # number of sub-quantizers
                self._index = faiss.IndexIVFPQ(quantizer, self.dim, nlist, m, 8)
            else:
                self._index = faiss.IndexFlatIP(self.dim)

            # GPU acceleration
            if self.config.use_gpu:
                try:
                    res = faiss.StandardGpuResources()
                    self._index = faiss.index_cpu_to_gpu(res, 0, self._index)
                    logger.info("FAISS index moved to GPU")
                except Exception as e:
                    logger.warning(f"GPU acceleration failed: {e}")

            self._is_built = True
            logger.info(f"FAISS index built: type={self.config.index_type}, dim={self.dim}")

    def add(self, user_id: str, embedding: np.ndarray, metadata: Optional[Dict] = None) -> int:
        """
        Add an embedding to the index.
        
        Args:
            user_id: User identifier
            embedding: L2-normalized embedding vector
            metadata: Optional metadata dict
            
        Returns:
            Internal FAISS ID
        """
        if not self._is_built:
            self.build()

        embedding = self._prepare_vector(embedding)

        with self._lock:
            faiss_id = self._next_id
            self._next_id += 1

            # Store metadata
            self._metadata[faiss_id] = {
                "user_id": user_id,
                "faiss_id": faiss_id,
                **(metadata or {}),
            }

            # Track user → IDs mapping
            if user_id not in self._user_to_ids:
                self._user_to_ids[user_id] = []
            self._user_to_ids[user_id].append(faiss_id)

            # Add to FAISS index
            import faiss
            if hasattr(self._index, "is_trained") and not self._index.is_trained:
                # IVF indices need training first — collect vectors and train
                logger.info("Training IVF index...")
                self._index.train(embedding.reshape(1, -1))

            self._index.add(embedding.reshape(1, -1))

            logger.debug(f"Added embedding for user={user_id}, faiss_id={faiss_id}")
            return faiss_id

    def add_batch(self, user_ids: List[str], embeddings: np.ndarray, metadata_list: Optional[List[Dict]] = None) -> List[int]:
        """Add a batch of embeddings."""
        if not self._is_built:
            self.build()

        embeddings = self._prepare_batch(embeddings)
        n = len(user_ids)
        ids = []

        with self._lock:
            # Train if IVF and not yet trained
            if hasattr(self._index, "is_trained") and not self._index.is_trained:
                if n >= self.config.nlist:
                    self._index.train(embeddings)
                else:
                    logger.warning("Not enough vectors to train IVF, using Flat index")
                    import faiss
                    self._index = faiss.IndexFlatIP(self.dim)

            for i in range(n):
                faiss_id = self._next_id
                self._next_id += 1
                ids.append(faiss_id)

                meta = metadata_list[i] if metadata_list else {}
                self._metadata[faiss_id] = {"user_id": user_ids[i], "faiss_id": faiss_id, **meta}

                if user_ids[i] not in self._user_to_ids:
                    self._user_to_ids[user_ids[i]] = []
                self._user_to_ids[user_ids[i]].append(faiss_id)

            self._index.add(embeddings)

        logger.info(f"Added batch of {n} embeddings")
        return ids

    def search(self, query: np.ndarray, top_k: int = 5) -> List[SearchResult]:
        """
        Search for the most similar embeddings.
        
        Args:
            query: L2-normalized query embedding
            top_k: Number of results to return
            
        Returns:
            List of SearchResult sorted by similarity (descending)
        """
        if not self._is_built or self._index.ntotal == 0:
            return []

        query = self._prepare_vector(query)

        with self._lock:
            # Set nprobe for IVF indices
            if hasattr(self._index, "nprobe"):
                self._index.nprobe = self.config.nprobe

            k = min(top_k, self._index.ntotal)
            distances, indices = self._index.search(query.reshape(1, -1), k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:  # FAISS returns -1 for missing
                continue
            meta = self._metadata.get(int(idx), {})
            results.append(SearchResult(
                user_id=meta.get("user_id", "unknown"),
                distance=float(dist),
                similarity=float(dist),  # Inner product = cosine similarity for L2-normed
                metadata=meta,
            ))

        # Sort by similarity descending
        results.sort(key=lambda r: r.similarity, reverse=True)
        return results

    def remove_user(self, user_id: str) -> int:
        """
        Remove all embeddings for a user.
        Note: FAISS Flat index doesn't support removal — we rebuild.
        """
        with self._lock:
            if user_id not in self._user_to_ids:
                return 0

            removed_ids = set(self._user_to_ids.pop(user_id))
            count = len(removed_ids)

            # Remove from metadata
            for fid in removed_ids:
                self._metadata.pop(fid, None)

            # Rebuild index without removed vectors
            self._rebuild_index()
            logger.info(f"Removed {count} embeddings for user={user_id}")
            return count

    def _rebuild_index(self) -> None:
        """Rebuild FAISS index from remaining metadata."""
        import faiss

        if not self._metadata:
            self._index = faiss.IndexFlatIP(self.dim)
            self._next_id = 0
            return

        # Collect remaining vectors (we need to re-add them)
        # This is a limitation — in production, use IDMap index
        logger.info("Rebuilding FAISS index...")
        # For now, we need stored embeddings — flag for rebuild on next add
        self.build(rebuild=True)

    def _prepare_vector(self, vec: np.ndarray) -> np.ndarray:
        """Ensure vector is correct shape and type."""
        vec = np.asarray(vec, dtype=np.float32).flatten()
        if vec.shape[0] != self.dim:
            raise IndexError(f"Expected {self.dim}-dim vector, got {vec.shape[0]}")
        # L2 normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec

    def _prepare_batch(self, vecs: np.ndarray) -> np.ndarray:
        """Prepare a batch of vectors."""
        vecs = np.asarray(vecs, dtype=np.float32)
        if vecs.ndim == 1:
            vecs = vecs.reshape(1, -1)
        if vecs.shape[1] != self.dim:
            raise IndexError(f"Expected {self.dim}-dim vectors, got {vecs.shape[1]}")
        # L2 normalize rows
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        return (vecs / norms).astype(np.float32)

    def save(self, path: Optional[str] = None) -> None:
        """Persist the index and metadata to disk."""
        import faiss

        index_path = path or self.config.index_path
        meta_path = self.config.metadata_path

        os.makedirs(os.path.dirname(index_path) or ".", exist_ok=True)

        with self._lock:
            # Save FAISS index
            if self._index is not None:
                # Move to CPU if on GPU
                cpu_index = self._index
                if self.config.use_gpu:
                    cpu_index = faiss.index_gpu_to_cpu(self._index)
                faiss.write_index(cpu_index, index_path)

            # Save metadata
            serializable_meta = {str(k): v for k, v in self._metadata.items()}
            with open(meta_path, "w") as f:
                json.dump({
                    "metadata": serializable_meta,
                    "user_to_ids": self._user_to_ids,
                    "next_id": self._next_id,
                    "dim": self.dim,
                }, f, indent=2)

        logger.info(f"Index saved: {self._index.ntotal} vectors → {index_path}")

    def load(self, path: Optional[str] = None) -> None:
        """Load index and metadata from disk."""
        import faiss

        index_path = path or self.config.index_path
        meta_path = self.config.metadata_path

        if not os.path.exists(index_path) or not os.path.exists(meta_path):
            logger.warning("No saved index found, starting fresh")
            self.build()
            return

        with self._lock:
            self._index = faiss.read_index(index_path)
            if self.config.use_gpu:
                try:
                    res = faiss.StandardGpuResources()
                    self._index = faiss.index_cpu_to_gpu(res, 0, self._index)
                except Exception:
                    pass

            with open(meta_path, "r") as f:
                data = json.load(f)

            self._metadata = {int(k): v for k, v in data.get("metadata", {}).items()}
            self._user_to_ids = data.get("user_to_ids", {})
            self._next_id = data.get("next_id", 0)
            self.dim = data.get("dim", self.dim)
            self._is_built = True

        logger.info(f"Index loaded: {self._index.ntotal} vectors from {index_path}")

    @property
    def total_vectors(self) -> int:
        return self._index.ntotal if self._index else 0

    @property
    def total_users(self) -> int:
        return len(self._user_to_ids)

    def get_stats(self) -> Dict:
        return {
            "total_vectors": self.total_vectors,
            "total_users": self.total_users,
            "index_type": self.config.index_type,
            "dimension": self.dim,
            "is_built": self._is_built,
        }
