"""
Face Recognition Service — MOCKED FOR LOCAL EXECUTION
"""
from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import RecognitionError
from app.core.logger import get_logger
from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.models.models import FaceEmbedding, RecognitionEvent, User
from app.repositories.repos import FaceEmbeddingRepository, RecognitionEventRepository, UserRepository

logger = get_logger(__name__)
FACE_DIR = Path(settings.FACE_IMAGES_DIR)
FACE_DIR.mkdir(parents=True, exist_ok=True)

class FaceRecognitionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._emb_repo = FaceEmbeddingRepository(db)
        self._user_repo = UserRepository(db)
        self._event_repo = RecognitionEventRepository(db)

    async def register_face(self, user_id: uuid.UUID, image_data: bytes) -> FaceEmbedding:
        """Mock face registration."""
        # 1. Mock DB Updates
        await self._emb_repo.deactivate_primary(user_id)

        face_emb = FaceEmbedding(
            user_id=user_id,
            embedding=[0.5] * 512, # mock embedding
            image_path="mock_path.jpg",
            model_name=settings.FACENET_MODEL,
            confidence=0.99,
            is_primary=True,
        )
        await self._emb_repo.create(face_emb)

        user = await self._user_repo.get_by_id(user_id)
        if user:
            user.is_face_registered = True

        await cache_delete_pattern("embeddings:*")
        logger.info("face_registered", user_id=str(user_id), confidence=0.99)
        return face_emb

    async def recognize(self, image_data: bytes, camera_id: uuid.UUID | None = None) -> Tuple[Optional[User], float, str]:
        """Mock 1:N identification. Just grabs any user."""
        start = time.perf_counter()

        stored = await self._get_embeddings_cached()
        if not stored:
            await self._log_event(None, camera_id, "unknown", 0.0, 100)
            return None, 0.0, "unknown"

        best_emb_data = stored[0] # Just match the first user as a mock

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        confidence = 98.5
        user = await self._user_repo.get_by_id(uuid.UUID(best_emb_data["user_id"]))
        result = "identified"
        
        await self._log_event(user.id if user else None, camera_id, result, confidence, elapsed_ms)
        return user, confidence, result

    async def verify(self, user_id: uuid.UUID, image_data: bytes) -> Tuple[bool, float]:
        """Mock 1:1 verification."""
        return True, 99.9

    async def _get_embeddings_cached(self) -> List[dict]:
        cached = await cache_get("embeddings:primary_all")
        if cached:
            return cached
        records = await self._emb_repo.get_all_primary()
        data = [{"user_id": str(e.user_id), "embedding": e.embedding} for e in records]
        await cache_set("embeddings:primary_all", data, ttl=300)
        return data

    async def _log_event(
        self, user_id: uuid.UUID | None, camera_id: uuid.UUID | None,
        result: str, confidence: float, elapsed_ms: int,
    ) -> None:
        event = RecognitionEvent(
            user_id=user_id, camera_id=camera_id,
            result=result, confidence=confidence,
            processing_time_ms=elapsed_ms,
        )
        await self._event_repo.create(event)
