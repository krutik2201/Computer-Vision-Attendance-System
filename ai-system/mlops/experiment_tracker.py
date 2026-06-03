"""
MLOps — MLflow experiment tracking, model registry, and DVC integration.

Provides a unified interface for tracking experiments, versioning models,
and managing the ML lifecycle.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.logger import get_logger

logger = get_logger("mlops")


class ExperimentTracker:
    """
    MLflow-based experiment tracking and model registry.
    
    Features:
    - Experiment creation and management
    - Parameter and metric logging
    - Artifact (model weights, plots) storage
    - Model versioning and registry
    - Run comparison and selection
    
    Usage:
        tracker = ExperimentTracker("cv-attendance-recognition")
        with tracker.start_run("facenet_v2") as run:
            tracker.log_params({"lr": 1e-4, "epochs": 50})
            tracker.log_metrics({"accuracy": 0.98, "f1": 0.97})
            tracker.log_artifact("models/best.pt")
            tracker.register_model("facenet512", "models/best.pt")
    """

    def __init__(self, experiment_name: str = "cv-attendance", tracking_uri: Optional[str] = None):
        self.experiment_name = experiment_name
        self._mlflow = None
        self._active_run = None
        self._tracking_uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "mlruns")

        self._init_mlflow()

    def _init_mlflow(self) -> None:
        try:
            import mlflow
            self._mlflow = mlflow
            mlflow.set_tracking_uri(self._tracking_uri)
            mlflow.set_experiment(self.experiment_name)
            logger.info(f"MLflow initialized: experiment={self.experiment_name}, uri={self._tracking_uri}")
        except ImportError:
            logger.warning("MLflow not installed — using local file tracking")
            self._mlflow = None

    def start_run(self, run_name: str, tags: Optional[Dict] = None):
        """Start a new experiment run (context manager)."""
        if self._mlflow:
            self._active_run = self._mlflow.start_run(run_name=run_name, tags=tags)
            return self._active_run
        else:
            return _LocalRun(run_name, self._tracking_uri)

    def end_run(self) -> None:
        if self._mlflow and self._active_run:
            self._mlflow.end_run()
            self._active_run = None

    def log_params(self, params: Dict[str, Any]) -> None:
        if self._mlflow:
            self._mlflow.log_params(params)
        else:
            logger.info(f"Params: {params}")

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        if self._mlflow:
            self._mlflow.log_metrics(metrics, step=step)
        else:
            logger.info(f"Metrics (step={step}): {metrics}")

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        if self._mlflow:
            self._mlflow.log_metric(key, value, step=step)

    def log_artifact(self, path: str, artifact_path: Optional[str] = None) -> None:
        if self._mlflow:
            self._mlflow.log_artifact(path, artifact_path)
        else:
            logger.info(f"Artifact: {path}")

    def log_model(self, model, model_name: str, **kwargs) -> None:
        """Log a model for later registry."""
        if self._mlflow:
            try:
                self._mlflow.pytorch.log_model(model, model_name, **kwargs)
            except Exception:
                try:
                    self._mlflow.tensorflow.log_model(model, model_name, **kwargs)
                except Exception:
                    logger.warning("Could not auto-detect framework for model logging")

    def register_model(self, model_name: str, model_path: str, version_desc: str = "") -> Optional[str]:
        """Register a model in the MLflow Model Registry."""
        if not self._mlflow:
            return None
        try:
            from mlflow.tracking import MlflowClient
            client = MlflowClient()
            # Create registered model if needed
            try:
                client.create_registered_model(model_name)
            except Exception:
                pass  # Already exists
            # Create model version
            run_id = self._mlflow.active_run().info.run_id if self._mlflow.active_run() else None
            result = client.create_model_version(
                name=model_name,
                source=model_path,
                run_id=run_id,
                description=version_desc,
            )
            logger.info(f"Model registered: {model_name} v{result.version}")
            return result.version
        except Exception as e:
            logger.warning(f"Model registration failed: {e}")
            return None

    def promote_model(self, model_name: str, version: str, stage: str = "Production") -> None:
        """Promote a model version to a stage (Staging, Production, Archived)."""
        if not self._mlflow:
            return
        try:
            from mlflow.tracking import MlflowClient
            client = MlflowClient()
            client.transition_model_version_stage(model_name, version, stage)
            logger.info(f"Model {model_name} v{version} promoted to {stage}")
        except Exception as e:
            logger.warning(f"Model promotion failed: {e}")

    def get_best_run(self, metric: str = "val_accuracy", maximize: bool = True) -> Optional[Dict]:
        """Get the best run from the current experiment."""
        if not self._mlflow:
            return None
        try:
            from mlflow.tracking import MlflowClient
            client = MlflowClient()
            experiment = client.get_experiment_by_name(self.experiment_name)
            if not experiment:
                return None
            order = "DESC" if maximize else "ASC"
            runs = client.search_runs(
                experiment_ids=[experiment.experiment_id],
                order_by=[f"metrics.{metric} {order}"],
                max_results=1,
            )
            if runs:
                run = runs[0]
                return {
                    "run_id": run.info.run_id,
                    "params": run.data.params,
                    "metrics": run.data.metrics,
                }
        except Exception as e:
            logger.warning(f"Best run query failed: {e}")
        return None


class _LocalRun:
    """Fallback local file-based run tracker when MLflow is not available."""

    def __init__(self, name: str, base_dir: str):
        self.name = name
        self.dir = Path(base_dir) / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.data = {"params": {}, "metrics": {}, "start": time.time()}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.data["end"] = time.time()
        with open(self.dir / "run.json", "w") as f:
            json.dump(self.data, f, indent=2)


class DVCManager:
    """
    DVC (Data Version Control) integration for dataset and model versioning.
    
    Tracks large binary files (datasets, model weights, embeddings)
    using DVC while keeping Git lean.
    """

    def __init__(self, repo_dir: str = "."):
        self.repo_dir = Path(repo_dir)

    def init(self) -> bool:
        """Initialize DVC in the repository."""
        import subprocess
        try:
            subprocess.run(["dvc", "init"], cwd=str(self.repo_dir), check=True, capture_output=True)
            logger.info("DVC initialized")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.warning(f"DVC init failed: {e}")
            return False

    def add(self, path: str) -> bool:
        """Add a file or directory to DVC tracking."""
        import subprocess
        try:
            subprocess.run(
                ["dvc", "add", path],
                cwd=str(self.repo_dir), check=True, capture_output=True,
            )
            logger.info(f"DVC tracked: {path}")
            return True
        except Exception as e:
            logger.warning(f"DVC add failed: {e}")
            return False

    def push(self, remote: str = "origin") -> bool:
        """Push DVC tracked files to remote storage."""
        import subprocess
        try:
            subprocess.run(
                ["dvc", "push", "-r", remote],
                cwd=str(self.repo_dir), check=True, capture_output=True,
            )
            logger.info("DVC push complete")
            return True
        except Exception as e:
            logger.warning(f"DVC push failed: {e}")
            return False

    def pull(self, remote: str = "origin") -> bool:
        """Pull DVC tracked files from remote storage."""
        import subprocess
        try:
            subprocess.run(
                ["dvc", "pull", "-r", remote],
                cwd=str(self.repo_dir), check=True, capture_output=True,
            )
            logger.info("DVC pull complete")
            return True
        except Exception as e:
            logger.warning(f"DVC pull failed: {e}")
            return False
