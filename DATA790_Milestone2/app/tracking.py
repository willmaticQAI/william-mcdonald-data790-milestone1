"""Experiment tracking. Uses MLflow when MLFLOW_TRACKING_URI is set and mlflow is
installed; otherwise writes one JSON file per run under runs/<experiment>/ so runs are
always reproducible evidence, with no extra infrastructure."""
from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from pathlib import Path


def _git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=5).stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


class RunTracker:
    def __init__(self, experiment: str, run_name: str, root: str | Path = "runs") -> None:
        self.experiment, self.run_name = experiment, run_name
        self.dir = Path(root) / experiment
        self.record = {"run_id": uuid.uuid4().hex[:12], "experiment": experiment,
                       "run_name": run_name, "git_sha": _git_sha(), "params": {}, "metrics": {}}
        self._mlflow = None

    def __enter__(self) -> "RunTracker":
        self.record["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if os.environ.get("MLFLOW_TRACKING_URI"):
            try:
                import mlflow  # optional dependency
                mlflow.set_experiment(self.experiment)
                mlflow.start_run(run_name=self.run_name)
                self._mlflow = mlflow
            except Exception:  # noqa: BLE001 - never lose the run because MLflow is down
                self._mlflow = None
        return self

    def log_params(self, params: dict) -> None:
        self.record["params"].update({k: str(v) for k, v in params.items()})
        if self._mlflow:
            self._mlflow.log_params({k: str(v) for k, v in params.items()})

    def log_metrics(self, metrics: dict) -> None:
        self.record["metrics"].update(metrics)
        if self._mlflow:
            self._mlflow.log_metrics({k: float(v) for k, v in metrics.items()})

    def __exit__(self, *exc) -> None:
        self.record["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / f"{self.run_name}-{self.record['run_id']}.json").write_text(
            json.dumps(self.record, indent=2) + "\n", encoding="utf-8")
        if self._mlflow:
            self._mlflow.end_run()
