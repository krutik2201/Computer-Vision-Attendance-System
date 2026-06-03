"""
Face recognition endpoints — register, verify, recognize.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import RecognitionError
from app.models.models import User
from app.schemas.domain import FaceRegisterResponse, RecognitionResponse, VerifyRequest
from app.services.face_recognition import FaceRecognitionService

router = APIRouter(prefix="/recognition", tags=["Face Recognition"])


async def _read_image(file: UploadFile) -> bytes:
    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise RecognitionError(f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")
    return data


@router.post("/register-face", response_model=FaceRegisterResponse,
             status_code=201, summary="Register / enroll a user's face")
async def register_face(
    image: UploadFile = File(..., description="Face image (JPEG/PNG)"),
    user_id: uuid.UUID = Form(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    data = await _read_image(image)
    svc = FaceRecognitionService(db)
    emb = await svc.register_face(user_id, data)
    return FaceRegisterResponse(
        user_id=emb.user_id, embedding_id=emb.id,
        confidence=emb.confidence, message="Face registered successfully",
    )


@router.post("/verify", response_model=RecognitionResponse,
             summary="1:1 face verification against a known user")
async def verify_face(
    image: UploadFile = File(...),
    user_id: uuid.UUID = Form(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    data = await _read_image(image)
    svc = FaceRecognitionService(db)
    matched, confidence = await svc.verify(user_id, data)
    user = await db.get(User, user_id) if matched else None
    return RecognitionResponse(
        recognized=matched,
        user_id=user_id if matched else None,
        name=user.full_name if user else None,
        confidence=confidence,
        result="identified" if matched else "unknown",
    )


@router.post("/recognize", response_model=RecognitionResponse,
             summary="1:N face identification against all enrolled users")
async def recognize_face(
    image: UploadFile = File(...),
    camera_id: uuid.UUID | None = Form(None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    data = await _read_image(image)
    svc = FaceRecognitionService(db)
    user, confidence, result = await svc.recognize(data, camera_id)
    return RecognitionResponse(
        recognized=user is not None,
        user_id=user.id if user else None,
        name=user.full_name if user else None,
        confidence=confidence,
        result=result,
    )
