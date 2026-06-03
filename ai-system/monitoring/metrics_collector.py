"""
AI Model Monitoring — real-time performance tracking, drift detection, and alerting.

Tracks inference latency, confidence distributions, error rates,
and detects model drift for proactive retraining alerts.
"""
from __future__ import annotations

import time
import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Deque, Dict, List, Optional

import numpy as np

from core.config import MonitoringConfig, get_ai_config
from core.logger import get_logger

logger = get_logger("model_monitor")


@dataclass
class InferenceMetric:
    """Single inference measurement."""
    timestamp: float
    latency_ms: float
    confidence: float
    result_type: str          # identified | unknown | low_confidence
    num_faces: int
    model_name: str = ""


class MetricsCollector:
    """
    Prometheus-compatible metrics collector for the AI inference pipeline.
    
    Tracks:
    - Inference latency (histogram)
    - Recognition confidence (histogram)
    - Face count per frame (gauge)
    - Recognition results (counter by type)
    - Error rate (counter)
    - Model drift indicators
    
    Exposes metrics at /metrics endpoint for Prometheus scraping.
    
    Usage:
        collector = MetricsCollector()
        collector.record_inference(latency_ms=45.2, confidence=0.95, result="identified")
        print(collector.get_summary())
    """

    def __init__(self, config: Optional[MonitoringConfig] = None, window_size: int = 1000):
        self.config = config or get_ai_config().monitoring
        self._window_size = window_size
        self._metrics: Deque[InferenceMetric] = deque(maxlen=window_size)
        self._lock = threading.Lock()

        # Counters
        self._total_inferences = 0
        self._total_errors = 0
        self._result_counts: Dict[str, int] = {
            "identified": 0, "unknown": 0, "low_confidence": 0, "error": 0,
        }
        self._start_time = time.time()

        # Drift tracking
        self._confidence_baseline: Optional[float] = None
        self._latency_baseline: Optional[float] = None

        # Prometheus registry (lazy)
        self._prom_metrics = None

    def record_inference(
        self,
        latency_ms: float,
        confidence: float,
        result_type: str,
        num_faces: int = 1,
        model_name: str = "",
    ) -> None:
        """Record a single inference event."""
        metric = InferenceMetric(
            timestamp=time.time(),
            latency_ms=latency_ms,
            confidence=confidence,
            result_type=result_type,
            num_faces=num_faces,
            model_name=model_name,
        )

        with self._lock:
            self._metrics.append(metric)
            self._total_inferences += 1
            self._result_counts[result_type] = self._result_counts.get(result_type, 0) + 1

        # Update Prometheus
        if self._prom_metrics:
            self._prom_metrics["latency"].observe(latency_ms / 1000.0)
            self._prom_metrics["confidence"].observe(confidence)
            self._prom_metrics["results"].labels(result=result_type).inc()
            self._prom_metrics["faces"].set(num_faces)

    def record_error(self, error_type: str = "general") -> None:
        """Record an inference error."""
        with self._lock:
            self._total_errors += 1
            self._result_counts["error"] = self._result_counts.get("error", 0) + 1

        if self._prom_metrics:
            self._prom_metrics["errors"].labels(type=error_type).inc()

    def get_summary(self, window_minutes: int = 5) -> Dict:
        """Get metrics summary for the last N minutes."""
        cutoff = time.time() - (window_minutes * 60)

        with self._lock:
            recent = [m for m in self._metrics if m.timestamp > cutoff]

        if not recent:
            return {
                "total_inferences": self._total_inferences,
                "total_errors": self._total_errors,
                "uptime_hours": (time.time() - self._start_time) / 3600,
                "window_minutes": window_minutes,
                "count": 0,
            }

        latencies = [m.latency_ms for m in recent]
        confidences = [m.confidence for m in recent if m.confidence > 0]

        return {
            "total_inferences": self._total_inferences,
            "total_errors": self._total_errors,
            "error_rate": self._total_errors / max(self._total_inferences, 1),
            "uptime_hours": round((time.time() - self._start_time) / 3600, 2),
            "window_minutes": window_minutes,
            "count": len(recent),
            "result_counts": dict(self._result_counts),
            "latency": {
                "avg_ms": round(np.mean(latencies), 2),
                "p50_ms": round(np.percentile(latencies, 50), 2),
                "p95_ms": round(np.percentile(latencies, 95), 2),
                "p99_ms": round(np.percentile(latencies, 99), 2),
                "max_ms": round(max(latencies), 2),
            },
            "confidence": {
                "avg": round(np.mean(confidences), 4) if confidences else 0,
                "min": round(min(confidences), 4) if confidences else 0,
                "std": round(np.std(confidences), 4) if confidences else 0,
            },
            "throughput_rps": round(len(recent) / (window_minutes * 60), 2),
        }

    def check_drift(self) -> Dict:
        """
        Check for model drift by comparing recent metrics to baselines.
        
        Returns drift indicators and alerts.
        """
        summary = self.get_summary(window_minutes=30)
        alerts = []

        if summary["count"] < 10:
            return {"drift_detected": False, "alerts": [], "message": "Insufficient data"}

        avg_conf = summary["confidence"]["avg"]
        avg_lat = summary["latency"]["avg_ms"]

        # Set baseline on first check
        if self._confidence_baseline is None:
            self._confidence_baseline = avg_conf
            self._latency_baseline = avg_lat
            return {"drift_detected": False, "baselines_set": True}

        # Confidence drift (>10% drop)
        conf_change = (avg_conf - self._confidence_baseline) / max(self._confidence_baseline, 1e-8)
        if conf_change < -0.10:
            alerts.append({
                "type": "confidence_drift",
                "severity": "warning",
                "message": f"Average confidence dropped {abs(conf_change)*100:.1f}% from baseline",
                "baseline": round(self._confidence_baseline, 4),
                "current": round(avg_conf, 4),
            })

        # Latency drift (>50% increase)
        lat_change = (avg_lat - self._latency_baseline) / max(self._latency_baseline, 1e-8)
        if lat_change > 0.50:
            alerts.append({
                "type": "latency_drift",
                "severity": "warning",
                "message": f"Average latency increased {lat_change*100:.1f}% from baseline",
                "baseline_ms": round(self._latency_baseline, 2),
                "current_ms": round(avg_lat, 2),
            })

        # High error rate
        error_rate = summary.get("error_rate", 0)
        if error_rate > 0.05:
            alerts.append({
                "type": "high_error_rate",
                "severity": "critical",
                "message": f"Error rate at {error_rate*100:.1f}%",
            })

        # Low confidence alert
        if avg_conf < self.config.confidence_alert_threshold:
            alerts.append({
                "type": "low_confidence",
                "severity": "warning",
                "message": f"Average confidence ({avg_conf:.3f}) below threshold ({self.config.confidence_alert_threshold})",
            })

        return {
            "drift_detected": len(alerts) > 0,
            "alerts": alerts,
            "metrics": summary,
        }

    def setup_prometheus(self, port: Optional[int] = None) -> None:
        """Initialize Prometheus metrics and start HTTP server."""
        try:
            from prometheus_client import (
                Counter, Gauge, Histogram, start_http_server,
            )

            self._prom_metrics = {
                "latency": Histogram(
                    "ai_inference_latency_seconds",
                    "Face recognition inference latency",
                    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
                ),
                "confidence": Histogram(
                    "ai_recognition_confidence",
                    "Face recognition confidence score",
                    buckets=[0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99],
                ),
                "results": Counter(
                    "ai_recognition_results_total",
                    "Recognition results by type",
                    ["result"],
                ),
                "faces": Gauge(
                    "ai_faces_detected",
                    "Number of faces in last frame",
                ),
                "errors": Counter(
                    "ai_inference_errors_total",
                    "Inference errors by type",
                    ["type"],
                ),
            }

            p = port or self.config.prometheus_port
            start_http_server(p)
            logger.info(f"Prometheus metrics server started on port {p}")

        except ImportError:
            logger.warning("prometheus_client not installed — metrics disabled")

    def reset_baseline(self) -> None:
        """Reset drift baselines to current values."""
        summary = self.get_summary(window_minutes=30)
        self._confidence_baseline = summary["confidence"]["avg"]
        self._latency_baseline = summary["latency"]["avg_ms"]
        logger.info("Drift baselines reset")
