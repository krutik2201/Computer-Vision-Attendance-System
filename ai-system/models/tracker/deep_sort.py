"""
DeepSORT Face Tracker — persistent identity tracking across video frames.

Prevents duplicate attendance marking by maintaining consistent track IDs
and associating recognition results with tracked individuals.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.config import TrackerConfig, get_ai_config
from core.logger import get_logger
from models.detector.face_detector import FaceDetection

logger = get_logger("tracker")


@dataclass
class Track:
    """A single tracked face across frames."""
    track_id: int
    bbox: Tuple[int, int, int, int]
    confidence: float
    embedding: Optional[np.ndarray] = None
    user_id: Optional[str] = None
    age: int = 0              # frames since last detection
    hits: int = 1             # total detections
    time_since_update: int = 0
    state: str = "tentative"  # tentative | confirmed | deleted
    history: list = field(default_factory=list)

    @property
    def is_confirmed(self) -> bool:
        return self.state == "confirmed"


def _iou(bb1: Tuple, bb2: Tuple) -> float:
    """Compute IoU between two bounding boxes."""
    x1 = max(bb1[0], bb2[0])
    y1 = max(bb1[1], bb2[1])
    x2 = min(bb1[2], bb2[2])
    y2 = min(bb1[3], bb2[3])

    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (bb1[2] - bb1[0]) * (bb1[3] - bb1[1])
    area2 = (bb2[2] - bb2[0]) * (bb2[3] - bb2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def _cosine_dist(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine distance between two embeddings."""
    if a is None or b is None:
        return 1.0
    dot = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 1.0
    return 1.0 - dot / (norm_a * norm_b)


class DeepSORTTracker:
    """
    Simplified DeepSORT tracker for face tracking in attendance scenarios.
    
    Combines IoU-based spatial matching with embedding-based appearance
    matching to maintain consistent track IDs across frames.
    
    Key features:
    - Prevents duplicate attendance by tracking individuals
    - Associates recognition results with persistent track IDs
    - Handles occlusions and temporary disappearances
    - Memory-efficient with configurable track limits
    
    Usage:
        tracker = DeepSORTTracker()
        tracks = tracker.update(detections, embeddings)
        for track in tracks:
            if track.is_confirmed:
                print(f"Track {track.track_id}: {track.bbox}")
    """

    def __init__(self, config: Optional[TrackerConfig] = None):
        self.config = config or get_ai_config().tracker
        self._tracks: List[Track] = []
        self._next_id: int = 1
        self._frame_count: int = 0

    def update(
        self,
        detections: List[FaceDetection],
        embeddings: Optional[List[np.ndarray]] = None,
    ) -> List[Track]:
        """
        Update tracker with new detections.
        
        Args:
            detections: Face detections from the current frame
            embeddings: Corresponding face embeddings (optional)
            
        Returns:
            List of active tracks (confirmed + tentative)
        """
        self._frame_count += 1

        if not detections:
            # Age all tracks
            for track in self._tracks:
                track.time_since_update += 1
                track.age += 1
            self._remove_stale_tracks()
            return [t for t in self._tracks if t.is_confirmed]

        # Prepare embeddings
        embs = embeddings or [None] * len(detections)

        # Match detections to existing tracks
        matched, unmatched_dets, unmatched_tracks = self._match(detections, embs)

        # Update matched tracks
        for track_idx, det_idx in matched:
            track = self._tracks[track_idx]
            det = detections[det_idx]
            track.bbox = det.bbox
            track.confidence = det.confidence
            if embs[det_idx] is not None:
                track.embedding = embs[det_idx]
            track.hits += 1
            track.time_since_update = 0
            track.history.append(det.bbox)
            if len(track.history) > 30:
                track.history = track.history[-30:]
            # Promote to confirmed
            if track.hits >= self.config.min_hits:
                track.state = "confirmed"

        # Create new tracks for unmatched detections
        for det_idx in unmatched_dets:
            det = detections[det_idx]
            track = Track(
                track_id=self._next_id,
                bbox=det.bbox,
                confidence=det.confidence,
                embedding=embs[det_idx],
                state="tentative",
                history=[det.bbox],
            )
            self._next_id += 1
            self._tracks.append(track)

        # Age unmatched tracks
        for track_idx in unmatched_tracks:
            self._tracks[track_idx].time_since_update += 1
            self._tracks[track_idx].age += 1

        self._remove_stale_tracks()
        return [t for t in self._tracks if t.is_confirmed]

    def _match(
        self,
        detections: List[FaceDetection],
        embeddings: List[Optional[np.ndarray]],
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """
        Match detections to tracks using cascaded matching:
        1. Embedding-based (appearance) matching
        2. IoU-based (spatial) matching for remaining
        """
        n_tracks = len(self._tracks)
        n_dets = len(detections)

        if n_tracks == 0:
            return [], list(range(n_dets)), []
        if n_dets == 0:
            return [], [], list(range(n_tracks))

        # Build cost matrix (combined embedding + IoU)
        cost_matrix = np.full((n_tracks, n_dets), 1e5)

        for i, track in enumerate(self._tracks):
            for j, det in enumerate(detections):
                # IoU cost (lower is better match)
                iou_score = _iou(track.bbox, det.bbox)
                iou_cost = 1.0 - iou_score

                # Embedding cost
                emb_cost = 1.0
                if track.embedding is not None and embeddings[j] is not None:
                    emb_cost = _cosine_dist(track.embedding, embeddings[j])

                # Combined cost (weighted)
                if emb_cost < self.config.max_cosine_distance:
                    cost_matrix[i, j] = 0.4 * emb_cost + 0.6 * iou_cost
                elif iou_score > self.config.iou_threshold:
                    cost_matrix[i, j] = iou_cost

        # Hungarian matching (greedy approximation for speed)
        matched = []
        unmatched_dets = list(range(n_dets))
        unmatched_tracks = list(range(n_tracks))

        # Sort by cost and greedily assign
        assignments = []
        for i in range(n_tracks):
            for j in range(n_dets):
                if cost_matrix[i, j] < 1.0:
                    assignments.append((cost_matrix[i, j], i, j))

        assignments.sort(key=lambda x: x[0])
        used_tracks = set()
        used_dets = set()

        for cost, t_idx, d_idx in assignments:
            if t_idx in used_tracks or d_idx in used_dets:
                continue
            matched.append((t_idx, d_idx))
            used_tracks.add(t_idx)
            used_dets.add(d_idx)

        unmatched_dets = [j for j in range(n_dets) if j not in used_dets]
        unmatched_tracks = [i for i in range(n_tracks) if i not in used_tracks]

        return matched, unmatched_dets, unmatched_tracks

    def _remove_stale_tracks(self) -> None:
        """Remove tracks that haven't been updated for too long."""
        active = []
        for track in self._tracks:
            if track.time_since_update > self.config.max_age:
                track.state = "deleted"
                logger.debug(f"Deleted stale track {track.track_id}")
            else:
                active.append(track)
        self._tracks = active

    def get_track_by_id(self, track_id: int) -> Optional[Track]:
        """Get a specific track by ID."""
        for track in self._tracks:
            if track.track_id == track_id:
                return track
        return None

    def associate_user(self, track_id: int, user_id: str) -> None:
        """Associate a recognized user_id with a track."""
        track = self.get_track_by_id(track_id)
        if track:
            track.user_id = user_id

    def reset(self) -> None:
        """Reset tracker state."""
        self._tracks.clear()
        self._next_id = 1
        self._frame_count = 0

    @property
    def active_tracks(self) -> int:
        return len([t for t in self._tracks if t.is_confirmed])

    @property
    def total_tracks(self) -> int:
        return len(self._tracks)
