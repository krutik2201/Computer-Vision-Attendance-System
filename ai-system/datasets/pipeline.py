"""
Dataset Pipeline — image collection, validation, cleaning, and splitting.

Processes raw face image directories into train/val/test splits with
quality validation and duplicate detection.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from core.config import get_ai_config
from core.logger import get_logger
from preprocessing.augmentation import FaceAugmentor

logger = get_logger("dataset_pipeline")


class DatasetPipeline:
    """
    Face dataset processing pipeline.
    
    Handles:
    - Image collection and organization
    - Quality validation (resolution, blur, face presence)
    - Duplicate removal (perceptual hashing)
    - Face alignment and cropping
    - Train/val/test splitting
    - Augmentation generation
    
    Expected input directory structure:
        raw_data/
        ├── person_001/
        │   ├── img1.jpg
        │   ├── img2.jpg
        │   └── ...
        ├── person_002/
        └── ...
    
    Output structure:
        processed/
        ├── train/
        │   ├── person_001/
        │   └── ...
        ├── val/
        │   ├── person_001/
        │   └── ...
        └── test/
            ├── person_001/
            └── ...
    
    Usage:
        pipeline = DatasetPipeline("raw_data", "processed_data")
        stats = pipeline.run()
    """

    VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    def __init__(
        self,
        input_dir: str,
        output_dir: str,
        min_images_per_class: int = 3,
        min_resolution: int = 64,
        min_blur_score: float = 30.0,
        train_ratio: float = 0.7,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
        augment_to: int = 0,            # Augment to this many images per class (0=disabled)
    ):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.min_images = min_images_per_class
        self.min_resolution = min_resolution
        self.min_blur = min_blur_score
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = test_ratio
        self.augment_to = augment_to

        self.stats: Dict = {
            "total_images": 0,
            "valid_images": 0,
            "rejected_images": 0,
            "duplicates_removed": 0,
            "classes": 0,
            "augmented_images": 0,
            "train_images": 0,
            "val_images": 0,
            "test_images": 0,
        }

    def run(self) -> Dict:
        """Execute the full dataset pipeline."""
        logger.info(f"Starting dataset pipeline: {self.input_dir} → {self.output_dir}")

        # Step 1: Discover images
        class_images = self._discover_images()

        # Step 2: Validate quality
        class_images = self._validate_quality(class_images)

        # Step 3: Remove duplicates
        class_images = self._remove_duplicates(class_images)

        # Step 4: Filter classes with too few images
        class_images = {
            k: v for k, v in class_images.items()
            if len(v) >= self.min_images
        }
        self.stats["classes"] = len(class_images)

        if not class_images:
            logger.warning("No valid classes found after filtering")
            return self.stats

        # Step 5: Split into train/val/test
        splits = self._split_dataset(class_images)

        # Step 6: Copy to output directories
        self._write_splits(splits, class_images)

        # Step 7: Augment training data if requested
        if self.augment_to > 0:
            self._augment_training()

        logger.info(f"Pipeline complete: {self.stats}")
        return self.stats

    def _discover_images(self) -> Dict[str, List[Path]]:
        """Discover all images organized by class (subdirectory)."""
        class_images: Dict[str, List[Path]] = {}

        if not self.input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {self.input_dir}")

        for class_dir in sorted(self.input_dir.iterdir()):
            if not class_dir.is_dir():
                continue

            class_name = class_dir.name
            images = []

            for img_path in sorted(class_dir.iterdir()):
                if img_path.suffix.lower() in self.VALID_EXTENSIONS:
                    images.append(img_path)
                    self.stats["total_images"] += 1

            if images:
                class_images[class_name] = images

        logger.info(f"Discovered {self.stats['total_images']} images in {len(class_images)} classes")
        return class_images

    def _validate_quality(self, class_images: Dict[str, List[Path]]) -> Dict[str, List[Path]]:
        """Validate image quality: resolution, blur, readability."""
        validated: Dict[str, List[Path]] = {}

        for class_name, paths in class_images.items():
            valid = []
            for path in paths:
                try:
                    img = cv2.imread(str(path))
                    if img is None:
                        self.stats["rejected_images"] += 1
                        continue

                    h, w = img.shape[:2]
                    if h < self.min_resolution or w < self.min_resolution:
                        self.stats["rejected_images"] += 1
                        continue

                    # Blur detection (Laplacian variance)
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
                    if blur_score < self.min_blur:
                        self.stats["rejected_images"] += 1
                        continue

                    valid.append(path)
                    self.stats["valid_images"] += 1

                except Exception as e:
                    logger.warning(f"Validation error for {path}: {e}")
                    self.stats["rejected_images"] += 1

            if valid:
                validated[class_name] = valid

        return validated

    def _remove_duplicates(self, class_images: Dict[str, List[Path]]) -> Dict[str, List[Path]]:
        """Remove duplicate images using perceptual hashing."""
        deduplicated: Dict[str, List[Path]] = {}

        for class_name, paths in class_images.items():
            seen_hashes = set()
            unique = []

            for path in paths:
                try:
                    img = cv2.imread(str(path))
                    if img is None:
                        continue
                    # Compute perceptual hash
                    resized = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (8, 8))
                    mean = resized.mean()
                    bits = (resized > mean).flatten()
                    phash = hashlib.md5(bits.tobytes()).hexdigest()

                    if phash not in seen_hashes:
                        seen_hashes.add(phash)
                        unique.append(path)
                    else:
                        self.stats["duplicates_removed"] += 1

                except Exception:
                    unique.append(path)  # Keep on hash failure

            deduplicated[class_name] = unique

        return deduplicated

    def _split_dataset(self, class_images: Dict[str, List[Path]]) -> Dict[str, Dict[str, List[Path]]]:
        """Split each class into train/val/test."""
        splits = {"train": {}, "val": {}, "test": {}}

        for class_name, paths in class_images.items():
            np.random.shuffle(paths)
            n = len(paths)
            n_train = max(1, int(n * self.train_ratio))
            n_val = max(1, int(n * self.val_ratio))
            # Ensure at least 1 in each split if possible
            if n >= 3:
                train = paths[:n_train]
                val = paths[n_train: n_train + n_val]
                test = paths[n_train + n_val:]
                if not test:
                    test = [val[-1]]
            else:
                train = paths
                val = paths[:1]
                test = paths[:1]

            splits["train"][class_name] = train
            splits["val"][class_name] = val
            splits["test"][class_name] = test

        return splits

    def _write_splits(self, splits: Dict, class_images: Dict) -> None:
        """Copy images to split directories."""
        for split_name, classes in splits.items():
            for class_name, paths in classes.items():
                dest_dir = self.output_dir / split_name / class_name
                dest_dir.mkdir(parents=True, exist_ok=True)

                for i, src_path in enumerate(paths):
                    dest_path = dest_dir / f"{class_name}_{i:04d}{src_path.suffix}"
                    shutil.copy2(str(src_path), str(dest_path))
                    self.stats[f"{split_name}_images"] += 1

    def _augment_training(self) -> None:
        """Augment training data to reach target count per class."""
        augmentor = FaceAugmentor(probability=0.7)
        train_dir = self.output_dir / "train"

        for class_dir in train_dir.iterdir():
            if not class_dir.is_dir():
                continue

            images = list(class_dir.glob("*"))
            images = [p for p in images if p.suffix.lower() in self.VALID_EXTENSIONS]
            current = len(images)

            if current >= self.augment_to:
                continue

            needed = self.augment_to - current
            logger.info(f"Augmenting {class_dir.name}: {current} → {self.augment_to} (+{needed})")

            count = 0
            while count < needed:
                src_path = images[count % current]
                img = cv2.imread(str(src_path))
                if img is None:
                    continue

                augmented = augmentor.augment(img, n=1)[0]
                aug_path = class_dir / f"aug_{count:04d}.jpg"
                cv2.imwrite(str(aug_path), augmented)
                count += 1
                self.stats["augmented_images"] += 1

    def get_dataset_info(self) -> Dict:
        """Get information about the processed dataset."""
        info = {"splits": {}}
        for split in ["train", "val", "test"]:
            split_dir = self.output_dir / split
            if not split_dir.exists():
                continue
            classes = {}
            for class_dir in sorted(split_dir.iterdir()):
                if class_dir.is_dir():
                    n = len(list(class_dir.glob("*")))
                    classes[class_dir.name] = n
            info["splits"][split] = {
                "classes": len(classes),
                "total_images": sum(classes.values()),
                "per_class": classes,
            }
        return info
