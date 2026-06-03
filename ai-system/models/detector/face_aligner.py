"""
Face Alignment Module — 5-point landmark-based affine alignment.

Normalizes face orientation for consistent embedding extraction,
dramatically improving recognition accuracy (5-10% improvement typically).
"""
from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np

from core.config import AlignmentConfig, get_ai_config
from core.exceptions import FaceAlignmentError
from core.logger import get_logger

logger = get_logger("face_aligner")

# Standard 5-point reference landmarks for a 112x112 aligned face
# (left_eye, right_eye, nose, mouth_left, mouth_right)
REFERENCE_LANDMARKS_112 = np.array([
    [38.2946, 51.6963],
    [73.5318, 51.5014],
    [56.0252, 71.7366],
    [41.5493, 92.3655],
    [70.7299, 92.2041],
], dtype=np.float32)

REFERENCE_LANDMARKS_160 = REFERENCE_LANDMARKS_112 * (160.0 / 112.0)


def _estimate_affine(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """
    Estimate similarity transform (rotation, scaling, translation)
    from source to destination landmarks using least-squares.
    """
    assert src.shape == dst.shape and src.shape[0] >= 3
    n = src.shape[0]

    # Build linear system: [x, y, 1, 0; y, -x, 0, 1] * [a, b, tx, ty]^T = [dst_x, dst_y]
    A = np.zeros((2 * n, 4))
    b = np.zeros(2 * n)

    for i in range(n):
        A[2 * i] = [src[i, 0], -src[i, 1], 1, 0]
        A[2 * i + 1] = [src[i, 1], src[i, 0], 0, 1]
        b[2 * i] = dst[i, 0]
        b[2 * i + 1] = dst[i, 1]

    params, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
    a, neg_b, tx, ty = params

    M = np.array([
        [a, -neg_b, tx],
        [neg_b, a, ty],
    ], dtype=np.float64)

    return M


class FaceAligner:
    """
    Landmark-based face alignment for consistent embedding extraction.
    
    Aligns faces using a similarity transform computed from detected
    5-point facial landmarks to standard reference positions.
    
    Usage:
        aligner = FaceAligner()
        aligned = aligner.align(image, landmarks)
    """

    def __init__(self, config: Optional[AlignmentConfig] = None):
        self.config = config or get_ai_config().alignment

    def align(
        self,
        image: np.ndarray,
        landmarks: Optional[np.ndarray] = None,
        bbox: Optional[Tuple[int, int, int, int]] = None,
        target_size: Optional[Tuple[int, int]] = None,
    ) -> np.ndarray:
        """
        Align a face image using landmarks or bounding box.
        
        Args:
            image: Full image (BGR)
            landmarks: 5-point facial landmarks array (5, 2)
            bbox: Face bounding box (x1, y1, x2, y2) — used if no landmarks
            target_size: Output size (W, H). Defaults to config value.
            
        Returns:
            Aligned face image of target_size
        """
        size = target_size or self.config.target_size

        if self.config.use_landmark_alignment and landmarks is not None:
            return self._align_with_landmarks(image, landmarks, size)
        elif bbox is not None:
            return self._align_with_bbox(image, bbox, size)
        else:
            raise FaceAlignmentError("Either landmarks or bbox must be provided")

    def _align_with_landmarks(
        self, image: np.ndarray, landmarks: np.ndarray, target_size: Tuple[int, int]
    ) -> np.ndarray:
        """Similarity-transform alignment using 5-point landmarks."""
        if landmarks.shape[0] < 5:
            raise FaceAlignmentError(f"Need 5 landmarks, got {landmarks.shape[0]}")

        src = landmarks[:5].astype(np.float32)

        # Select reference based on target size
        if target_size[0] == 112:
            ref = REFERENCE_LANDMARKS_112
        elif target_size[0] == 160:
            ref = REFERENCE_LANDMARKS_160
        else:
            # Scale reference to arbitrary target
            scale = target_size[0] / 112.0
            ref = REFERENCE_LANDMARKS_112 * scale

        M = _estimate_affine(src, ref)
        aligned = cv2.warpAffine(
            image, M, target_size,
            borderMode=cv2.BORDER_REPLICATE,
        )
        return aligned

    def _align_with_bbox(
        self, image: np.ndarray, bbox: Tuple[int, int, int, int], target_size: Tuple[int, int]
    ) -> np.ndarray:
        """Simple crop + resize alignment using bounding box with margin."""
        x1, y1, x2, y2 = bbox
        h, w = image.shape[:2]

        # Add margin
        face_w = x2 - x1
        face_h = y2 - y1
        margin = int(max(face_w, face_h) * self.config.margin)

        x1 = max(0, x1 - margin)
        y1 = max(0, y1 - margin)
        x2 = min(w, x2 + margin)
        y2 = min(h, y2 + margin)

        crop = image[y1:y2, x1:x2]
        if crop.size == 0:
            raise FaceAlignmentError("Empty face crop after margin adjustment")

        aligned = cv2.resize(crop, target_size, interpolation=cv2.INTER_LINEAR)
        return aligned

    def align_for_facenet(
        self, image: np.ndarray, landmarks: Optional[np.ndarray] = None,
        bbox: Optional[Tuple[int, int, int, int]] = None,
    ) -> np.ndarray:
        """Align specifically for FaceNet (160x160)."""
        return self.align(image, landmarks, bbox, target_size=(160, 160))

    def align_for_arcface(
        self, image: np.ndarray, landmarks: Optional[np.ndarray] = None,
        bbox: Optional[Tuple[int, int, int, int]] = None,
    ) -> np.ndarray:
        """Align specifically for ArcFace (112x112)."""
        return self.align(image, landmarks, bbox, target_size=(112, 112))

    def preprocess_face(
        self, face_image: np.ndarray, target_size: Optional[Tuple[int, int]] = None
    ) -> np.ndarray:
        """
        Preprocess a face image for embedding extraction.
        Applies: resize → RGB conversion → normalization → CHW transposition.
        """
        size = target_size or self.config.target_size
        img = cv2.resize(face_image, size, interpolation=cv2.INTER_LINEAR)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.astype(np.float32) / 255.0
        # Normalize using ImageNet-style normalization
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        img = (img - mean) / std
        # HWC → CHW
        img = np.transpose(img, (2, 0, 1))
        return img
