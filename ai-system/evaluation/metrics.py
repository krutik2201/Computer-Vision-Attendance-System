"""
Model Evaluation Framework — comprehensive metrics for face recognition models.

Computes: Accuracy, Precision, Recall, F1, ROC-AUC, CMC curves,
confusion matrices, and generates visual evaluation reports.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.logger import get_logger

logger = get_logger("evaluation")


@dataclass
class EvaluationReport:
    """Complete evaluation report for a face recognition model."""
    model_name: str = ""
    dataset_name: str = ""
    total_samples: int = 0
    total_classes: int = 0
    # Classification metrics
    accuracy: float = 0.0
    top1_accuracy: float = 0.0
    top5_accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    # Verification metrics
    tar_at_far_001: float = 0.0       # True Accept Rate @ FAR=0.1%
    tar_at_far_01: float = 0.0        # True Accept Rate @ FAR=1%
    eer: float = 0.0                  # Equal Error Rate
    auc: float = 0.0                  # ROC Area Under Curve
    # Performance
    avg_inference_ms: float = 0.0
    throughput_fps: float = 0.0
    # Confusion data
    confusion_matrix: Optional[np.ndarray] = None
    per_class_accuracy: Dict[str, float] = field(default_factory=dict)
    # Thresholds
    optimal_threshold: float = 0.0
    evaluation_time_s: float = 0.0

    def to_dict(self) -> dict:
        return {
            "model": self.model_name,
            "dataset": self.dataset_name,
            "samples": self.total_samples,
            "classes": self.total_classes,
            "accuracy": round(self.accuracy, 4),
            "top1_accuracy": round(self.top1_accuracy, 4),
            "top5_accuracy": round(self.top5_accuracy, 4),
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1_score": round(self.f1_score, 4),
            "tar_far_001": round(self.tar_at_far_001, 4),
            "tar_far_01": round(self.tar_at_far_01, 4),
            "eer": round(self.eer, 4),
            "auc": round(self.auc, 4),
            "avg_inference_ms": round(self.avg_inference_ms, 2),
            "throughput_fps": round(self.throughput_fps, 1),
            "optimal_threshold": round(self.optimal_threshold, 4),
            "per_class_accuracy": {k: round(v, 4) for k, v in self.per_class_accuracy.items()},
        }

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info(f"Report saved to {path}")


class ModelEvaluator:
    """
    Comprehensive face recognition model evaluator.
    
    Evaluation modes:
    1. Closed-set identification: classify known identities
    2. Open-set verification: genuine/impostor pair matching
    3. Performance profiling: latency and throughput
    
    Usage:
        evaluator = ModelEvaluator(embedder, faiss_index)
        report = evaluator.evaluate(test_dir)
        report.save("evaluation/report.json")
        evaluator.plot_results(report, "evaluation/plots/")
    """

    def __init__(self, embedder=None, faiss_index=None):
        self.embedder = embedder
        self.faiss_index = faiss_index

    def evaluate_identification(
        self,
        query_embeddings: np.ndarray,
        query_labels: np.ndarray,
        gallery_embeddings: np.ndarray,
        gallery_labels: np.ndarray,
        model_name: str = "model",
    ) -> EvaluationReport:
        """
        Closed-set identification evaluation.
        
        For each query, find the nearest gallery embedding and check
        if the predicted label matches the true label.
        """
        start = time.perf_counter()
        report = EvaluationReport(model_name=model_name)
        report.total_samples = len(query_embeddings)
        report.total_classes = len(np.unique(gallery_labels))

        # Compute distance matrix
        # Using inner product (cosine similarity for L2-normed)
        sim_matrix = query_embeddings @ gallery_embeddings.T

        # Top-1 accuracy
        top1_preds = gallery_labels[np.argmax(sim_matrix, axis=1)]
        report.top1_accuracy = float(np.mean(top1_preds == query_labels))
        report.accuracy = report.top1_accuracy

        # Top-5 accuracy
        top5_indices = np.argsort(sim_matrix, axis=1)[:, -5:]
        top5_correct = 0
        for i, label in enumerate(query_labels):
            if label in gallery_labels[top5_indices[i]]:
                top5_correct += 1
        report.top5_accuracy = top5_correct / max(len(query_labels), 1)

        # Per-class accuracy
        unique_labels = np.unique(query_labels)
        for label in unique_labels:
            mask = query_labels == label
            class_acc = float(np.mean(top1_preds[mask] == query_labels[mask]))
            report.per_class_accuracy[str(label)] = class_acc

        # Precision, Recall, F1 (macro average)
        report.precision, report.recall, report.f1_score = self._compute_prf(
            query_labels, top1_preds, unique_labels
        )

        # Confusion matrix
        report.confusion_matrix = self._confusion_matrix(
            query_labels, top1_preds, unique_labels
        )

        report.evaluation_time_s = time.perf_counter() - start
        return report

    def evaluate_verification(
        self,
        embeddings: np.ndarray,
        labels: np.ndarray,
        model_name: str = "model",
        n_thresholds: int = 100,
    ) -> EvaluationReport:
        """
        Open-set verification evaluation.
        
        Generate genuine (same person) and impostor (different person) pairs,
        compute ROC curve, EER, and TAR@FAR metrics.
        """
        start = time.perf_counter()
        report = EvaluationReport(model_name=model_name)
        report.total_samples = len(embeddings)
        report.total_classes = len(np.unique(labels))

        # Generate pairs
        genuine_scores, impostor_scores = self._generate_pair_scores(embeddings, labels)

        if len(genuine_scores) == 0 or len(impostor_scores) == 0:
            logger.warning("Insufficient pairs for verification evaluation")
            return report

        # ROC analysis
        thresholds = np.linspace(0, 1, n_thresholds)
        tars = []  # True Accept Rates
        fars = []  # False Accept Rates

        for thresh in thresholds:
            tar = np.mean(genuine_scores >= thresh)
            far = np.mean(impostor_scores >= thresh)
            tars.append(tar)
            fars.append(far)

        tars = np.array(tars)
        fars = np.array(fars)

        # AUC (trapezoidal rule)
        sorted_idx = np.argsort(fars)
        report.auc = float(np.trapz(tars[sorted_idx], fars[sorted_idx]))

        # EER (where TAR = 1 - FAR)
        frrs = 1 - tars  # False Reject Rates
        eer_idx = np.argmin(np.abs(frrs - fars))
        report.eer = float((frrs[eer_idx] + fars[eer_idx]) / 2)

        # TAR@FAR
        for target_far, attr in [(0.001, "tar_at_far_001"), (0.01, "tar_at_far_01")]:
            idx = np.argmin(np.abs(fars - target_far))
            setattr(report, attr, float(tars[idx]))

        # Optimal threshold (maximize TAR - FAR)
        optimal_idx = np.argmax(tars - fars)
        report.optimal_threshold = float(thresholds[optimal_idx])

        report.evaluation_time_s = time.perf_counter() - start
        return report

    def benchmark_performance(
        self,
        embedder,
        test_images: List[np.ndarray],
        n_runs: int = 3,
    ) -> Dict:
        """Benchmark inference latency and throughput."""
        latencies = []

        for run in range(n_runs):
            for img in test_images:
                t0 = time.perf_counter()
                _ = embedder.extract(img)
                latencies.append((time.perf_counter() - t0) * 1000)

        latencies = np.array(latencies)
        return {
            "avg_ms": float(np.mean(latencies)),
            "p50_ms": float(np.percentile(latencies, 50)),
            "p95_ms": float(np.percentile(latencies, 95)),
            "p99_ms": float(np.percentile(latencies, 99)),
            "throughput_fps": 1000.0 / max(np.mean(latencies), 1e-6),
            "total_images": len(test_images) * n_runs,
        }

    def _generate_pair_scores(
        self, embeddings: np.ndarray, labels: np.ndarray, max_pairs: int = 10000,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Generate genuine and impostor pair similarity scores."""
        n = len(embeddings)
        genuine = []
        impostor = []

        rng = np.random.default_rng(42)
        indices = rng.permutation(n)

        for i in range(min(n, max_pairs)):
            for j in range(i + 1, min(n, max_pairs)):
                sim = float(np.dot(embeddings[indices[i]], embeddings[indices[j]]))
                if labels[indices[i]] == labels[indices[j]]:
                    genuine.append(sim)
                else:
                    impostor.append(sim)
                if len(genuine) > max_pairs and len(impostor) > max_pairs:
                    break
            if len(genuine) > max_pairs and len(impostor) > max_pairs:
                break

        return np.array(genuine), np.array(impostor)

    @staticmethod
    def _compute_prf(y_true, y_pred, classes) -> Tuple[float, float, float]:
        """Compute macro-averaged precision, recall, F1."""
        precisions, recalls = [], []
        for cls in classes:
            tp = np.sum((y_pred == cls) & (y_true == cls))
            fp = np.sum((y_pred == cls) & (y_true != cls))
            fn = np.sum((y_pred != cls) & (y_true == cls))
            p = tp / max(tp + fp, 1)
            r = tp / max(tp + fn, 1)
            precisions.append(p)
            recalls.append(r)
        precision = float(np.mean(precisions))
        recall = float(np.mean(recalls))
        f1 = 2 * precision * recall / max(precision + recall, 1e-8)
        return precision, recall, f1

    @staticmethod
    def _confusion_matrix(y_true, y_pred, classes) -> np.ndarray:
        """Build confusion matrix."""
        n = len(classes)
        cls_to_idx = {c: i for i, c in enumerate(classes)}
        matrix = np.zeros((n, n), dtype=np.int32)
        for true, pred in zip(y_true, y_pred):
            if true in cls_to_idx and pred in cls_to_idx:
                matrix[cls_to_idx[true], cls_to_idx[pred]] += 1
        return matrix

    def plot_results(self, report: EvaluationReport, output_dir: str) -> None:
        """Generate evaluation plots (requires matplotlib)."""
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            logger.warning("matplotlib not installed — skipping plot generation")
            return

        os.makedirs(output_dir, exist_ok=True)

        # Confusion matrix
        if report.confusion_matrix is not None and report.confusion_matrix.size > 0:
            fig, ax = plt.subplots(figsize=(10, 8))
            im = ax.imshow(report.confusion_matrix, cmap="Blues")
            ax.set_title(f"Confusion Matrix — {report.model_name}")
            ax.set_xlabel("Predicted")
            ax.set_ylabel("True")
            fig.colorbar(im)
            fig.tight_layout()
            fig.savefig(os.path.join(output_dir, "confusion_matrix.png"), dpi=150)
            plt.close(fig)

        # Per-class accuracy bar chart
        if report.per_class_accuracy:
            fig, ax = plt.subplots(figsize=(12, 5))
            classes = list(report.per_class_accuracy.keys())[:30]
            accs = [report.per_class_accuracy[c] for c in classes]
            ax.bar(range(len(classes)), accs, color="#3b82f6")
            ax.set_xticks(range(len(classes)))
            ax.set_xticklabels(classes, rotation=45, ha="right", fontsize=7)
            ax.set_ylabel("Accuracy")
            ax.set_title(f"Per-Class Accuracy — {report.model_name}")
            ax.set_ylim(0, 1.05)
            ax.axhline(y=report.accuracy, color="red", linestyle="--", label=f"Mean={report.accuracy:.3f}")
            ax.legend()
            fig.tight_layout()
            fig.savefig(os.path.join(output_dir, "per_class_accuracy.png"), dpi=150)
            plt.close(fig)

        # Summary text
        summary_path = os.path.join(output_dir, "summary.txt")
        with open(summary_path, "w") as f:
            f.write(f"Model: {report.model_name}\n")
            f.write(f"Accuracy: {report.accuracy:.4f}\n")
            f.write(f"Top-5 Accuracy: {report.top5_accuracy:.4f}\n")
            f.write(f"Precision: {report.precision:.4f}\n")
            f.write(f"Recall: {report.recall:.4f}\n")
            f.write(f"F1 Score: {report.f1_score:.4f}\n")
            f.write(f"AUC: {report.auc:.4f}\n")
            f.write(f"EER: {report.eer:.4f}\n")

        logger.info(f"Plots saved to {output_dir}")
