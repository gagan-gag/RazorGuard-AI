"""
RazorGuard AI — Standalone Evaluation & Metric Inspector
Loads saved models and runs validation checks on arbitrary sets or test splits.
"""

import os
import json
import joblib
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def load_champion_metrics() -> dict:
    """Load latest champion metrics from evaluation artifacts."""
    artifact_path = os.path.join(BASE_DIR, "ml", "evaluation", "artifacts", "metrics.json")
    if os.path.exists(artifact_path):
        with open(artifact_path, "r") as f:
            return json.load(f)
    return {}


def load_feature_importance() -> dict:
    """Load saved feature importances."""
    artifact_path = os.path.join(BASE_DIR, "ml", "evaluation", "artifacts", "feature_importance.json")
    if os.path.exists(artifact_path):
        with open(artifact_path, "r") as f:
            return json.load(f)
    return {}


def load_confusion_matrix() -> dict:
    """Load saved confusion matrix."""
    artifact_path = os.path.join(BASE_DIR, "ml", "evaluation", "artifacts", "confusion_matrix.json")
    if os.path.exists(artifact_path):
        with open(artifact_path, "r") as f:
            return json.load(f)
    return {}
