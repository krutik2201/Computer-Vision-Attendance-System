"""
Data Augmentation Pipeline — comprehensive augmentation suite for face images.

Improves recognition robustness across diverse lighting, angles, occlusions,
and environmental conditions.
"""
from __future__ import annotations

import random
from typing import List, Optional, Tuple

import cv2
import numpy as np

from core.logger import get_logger

logger = get_logger("augmentation")


class FaceAugmentor:
    """
    Face-specific data augmentation pipeline.
    
    Augmentations designed for face recognition training:
    - Lighting: brightness, contrast, gamma
    - Geometric: rotation, horizontal flip, cropping
    - Noise: gaussian, salt-and-pepper
    - Blur: gaussian, motion
    - Occlusion: random patch simulation
    - Color: hue shift, saturation, channel swap
    
    Usage:
        augmentor = FaceAugmentor(probability=0.5)
        augmented_images = augmentor.augment(image, n=5)
    """

    def __init__(self, probability: float = 0.5, seed: Optional[int] = None):
        self.p = probability
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

    def augment(self, image: np.ndarray, n: int = 1) -> List[np.ndarray]:
        """
        Generate n augmented versions of the input image.
        
        Args:
            image: Input face image (BGR)
            n: Number of augmented copies to generate
            
        Returns:
            List of augmented images
        """
        results = []
        for _ in range(n):
            aug = image.copy()
            # Randomly apply augmentations
            if random.random() < self.p:
                aug = self.random_brightness(aug)
            if random.random() < self.p:
                aug = self.random_contrast(aug)
            if random.random() < self.p:
                aug = self.random_rotation(aug)
            if random.random() < self.p * 0.5:
                aug = self.horizontal_flip(aug)
            if random.random() < self.p * 0.3:
                aug = self.gaussian_noise(aug)
            if random.random() < self.p * 0.3:
                aug = self.gaussian_blur(aug)
            if random.random() < self.p * 0.2:
                aug = self.random_occlusion(aug)
            if random.random() < self.p * 0.3:
                aug = self.random_crop(aug)
            if random.random() < self.p * 0.2:
                aug = self.gamma_correction(aug)
            if random.random() < self.p * 0.2:
                aug = self.color_jitter(aug)
            results.append(aug)
        return results

    @staticmethod
    def random_brightness(image: np.ndarray, low: float = 0.6, high: float = 1.4) -> np.ndarray:
        """Randomly adjust brightness."""
        factor = random.uniform(low, high)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * factor, 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    @staticmethod
    def random_contrast(image: np.ndarray, low: float = 0.7, high: float = 1.3) -> np.ndarray:
        """Randomly adjust contrast."""
        factor = random.uniform(low, high)
        mean = np.mean(image, axis=(0, 1), keepdims=True)
        return np.clip((image - mean) * factor + mean, 0, 255).astype(np.uint8)

    @staticmethod
    def random_rotation(image: np.ndarray, max_angle: float = 15.0) -> np.ndarray:
        """Randomly rotate the image."""
        angle = random.uniform(-max_angle, max_angle)
        h, w = image.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        return cv2.warpAffine(image, M, (w, h), borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def horizontal_flip(image: np.ndarray) -> np.ndarray:
        """Horizontal flip."""
        return cv2.flip(image, 1)

    @staticmethod
    def gaussian_noise(image: np.ndarray, std: float = 15.0) -> np.ndarray:
        """Add Gaussian noise."""
        noise = np.random.normal(0, std, image.shape).astype(np.float32)
        return np.clip(image.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    @staticmethod
    def salt_pepper_noise(image: np.ndarray, amount: float = 0.01) -> np.ndarray:
        """Add salt-and-pepper noise."""
        out = image.copy()
        n_salt = int(amount * image.size / 2)
        n_pepper = int(amount * image.size / 2)

        # Salt
        coords = tuple(np.random.randint(0, d, n_salt) for d in image.shape[:2])
        out[coords[0], coords[1]] = 255

        # Pepper
        coords = tuple(np.random.randint(0, d, n_pepper) for d in image.shape[:2])
        out[coords[0], coords[1]] = 0

        return out

    @staticmethod
    def gaussian_blur(image: np.ndarray, max_kernel: int = 5) -> np.ndarray:
        """Apply Gaussian blur."""
        k = random.choice([3, 5])
        return cv2.GaussianBlur(image, (k, k), 0)

    @staticmethod
    def motion_blur(image: np.ndarray, kernel_size: int = 7) -> np.ndarray:
        """Apply motion blur."""
        kernel = np.zeros((kernel_size, kernel_size))
        # Random direction
        if random.random() < 0.5:
            kernel[kernel_size // 2, :] = 1.0  # Horizontal
        else:
            kernel[:, kernel_size // 2] = 1.0  # Vertical
        kernel /= kernel_size
        return cv2.filter2D(image, -1, kernel)

    @staticmethod
    def random_occlusion(image: np.ndarray, max_ratio: float = 0.25) -> np.ndarray:
        """Simulate partial occlusion (sunglasses, hand, etc.)."""
        h, w = image.shape[:2]
        out = image.copy()
        # Random rectangle
        rw = int(w * random.uniform(0.1, max_ratio))
        rh = int(h * random.uniform(0.1, max_ratio))
        rx = random.randint(0, max(w - rw, 1))
        ry = random.randint(0, max(h - rh, 1))
        # Fill with random color or black
        color = random.choice([(0, 0, 0), (128, 128, 128), tuple(np.random.randint(0, 255, 3).tolist())])
        cv2.rectangle(out, (rx, ry), (rx + rw, ry + rh), color, -1)
        return out

    @staticmethod
    def random_crop(image: np.ndarray, min_ratio: float = 0.85) -> np.ndarray:
        """Random crop and resize back to original size."""
        h, w = image.shape[:2]
        ratio = random.uniform(min_ratio, 1.0)
        new_h, new_w = int(h * ratio), int(w * ratio)
        y = random.randint(0, h - new_h)
        x = random.randint(0, w - new_w)
        cropped = image[y: y + new_h, x: x + new_w]
        return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)

    @staticmethod
    def gamma_correction(image: np.ndarray, low: float = 0.5, high: float = 2.0) -> np.ndarray:
        """Apply gamma correction."""
        gamma = random.uniform(low, high)
        inv_gamma = 1.0 / gamma
        table = np.array(
            [((i / 255.0) ** inv_gamma) * 255 for i in range(256)]
        ).astype(np.uint8)
        return cv2.LUT(image, table)

    @staticmethod
    def color_jitter(image: np.ndarray) -> np.ndarray:
        """Random color jitter: hue, saturation, value shifts."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 0] = (hsv[:, :, 0] + random.uniform(-10, 10)) % 180
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * random.uniform(0.8, 1.2), 0, 255)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * random.uniform(0.8, 1.2), 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
