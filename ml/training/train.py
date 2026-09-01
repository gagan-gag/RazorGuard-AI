"""
RazorGuard AI — ML Model Training & Leakage-Safe Evaluation Pipeline
Trains:
  1. Baseline: Logistic Regression
  2. Primary: XGBoost Classifier
Evaluates on untouched held-out temporal test set.
Computes real classification & false-positive financial metrics, generates SHAP explainer,
and exports production model artifacts.
"""

import os
import sys
import json
import joblib
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve,
)
import xgboost as xgb
import shap

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.features.feature_pipeline import RiskFeaturePipeline, FEATURE_COLUMNS
from scripts.generate_data import generate_transactions

MODEL_VERSION = "v1.0.0-xgb-champion"


def calculate_metrics(y_true: np.ndarray, y_prob: np.ndarray, amounts: np.ndarray = None, threshold: float = 0.5) -> dict:
    """Calculate all real classification & false-positive financial performance metrics."""
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()

    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0

    # Financial analysis on false positives and negatives
    fp_cost = 0.0
    fp_avg = 0.0
    fp_max = 0.0
    fn_exposure = 0.0
    tp_detected_value = 0.0

    if amounts is not None:
        fp_mask = (y_true == 0) & (y_pred == 1)
        fn_mask = (y_true == 1) & (y_pred == 0)
        tp_mask = (y_true == 1) & (y_pred == 1)

        fp_amounts = amounts[fp_mask]
        fn_amounts = amounts[fn_mask]
        tp_amounts = amounts[tp_mask]

        fp_cost = float(np.sum(fp_amounts))
        fp_avg = float(np.mean(fp_amounts)) if len(fp_amounts) > 0 else 0.0
        fp_max = float(np.max(fp_amounts)) if len(fp_amounts) > 0 else 0.0
        fn_exposure = float(np.sum(fn_amounts))
        tp_detected_value = float(np.sum(tp_amounts))

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "auc_roc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "false_positive_cost": round(fp_cost, 2),
        "avg_false_positive_amount": round(fp_avg, 2),
        "max_false_positive_amount": round(fp_max, 2),
        "false_negative_exposure": round(fn_exposure, 2),
        "true_positive_detected_value": round(tp_detected_value, 2),
        "confusion_matrix": {
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
        },
    }


def train_and_evaluate(data_path: str = None) -> dict:
    print("[*] RazorGuard AI — Starting Leakage-Safe Model Training Pipeline")
    models_dir = os.path.join(BASE_DIR, "ml", "models")
    artifacts_dir = os.path.join(BASE_DIR, "ml", "evaluation", "artifacts")
    data_dir = os.path.join(BASE_DIR, "data")
    ml_data_dir = os.path.join(BASE_DIR, "ml", "data")

    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(artifacts_dir, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(ml_data_dir, exist_ok=True)

    default_csv = os.path.join(data_dir, "synthetic_transactions.csv")

    # 1. Load or generate dataset
    if data_path and os.path.exists(data_path):
        print(f"[*] Loading dataset from {data_path}...")
        df = pd.read_csv(data_path)
    elif os.path.exists(default_csv):
        print(f"[*] Loading dataset from {default_csv}...")
        df = pd.read_csv(default_csv)
    else:
        print("[*] Generating new 50,000 synthetic transaction dataset...")
        df, _, _ = generate_transactions(num_transactions=50000)
        df.to_csv(default_csv, index=False)
        df.to_csv(os.path.join(ml_data_dir, "transactions_train.csv"), index=False)

    print(f"[*] Dataset loaded: {len(df):,} records, {df['is_suspicious'].sum():,} positive fraud cases ({df['is_suspicious'].mean()*100:.2f}%)")

    # 2. Leakage-Safe Temporal Split
    if "timestamp" in df.columns:
        df = df.sort_values("timestamp").reset_index(drop=True)

    n_total = len(df)
    n_train = int(n_total * 0.70)
    n_val = int(n_total * 0.15)
    
    df_train = df.iloc[:n_train].copy()
    df_val = df.iloc[n_train:n_train + n_val].copy()
    df_test = df.iloc[n_train + n_val:].copy()

    print(f"[*] Temporal split sizes — Train: {len(df_train):,} | Val: {len(df_val):,} | Test: {len(df_test):,}")

    # 3. Feature Extraction
    pipeline = RiskFeaturePipeline()
    X_train = pipeline.transform(df_train)
    y_train = df_train["is_suspicious"].astype(int).values

    X_val = pipeline.transform(df_val)
    y_val = df_val["is_suspicious"].astype(int).values

    X_test = pipeline.transform(df_test)
    y_test = df_test["is_suspicious"].astype(int).values
    test_amounts = df_test["amount"].values

    # 4. Train Baseline Model (Logistic Regression)
    print("\n--- Training Baseline (Logistic Regression) ---")
    baseline_clf = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)),
    ])
    baseline_clf.fit(X_train, y_train)
    baseline_test_prob = baseline_clf.predict_proba(X_test)[:, 1]
    baseline_metrics = calculate_metrics(y_test, baseline_test_prob, amounts=test_amounts)
    print(f"[Baseline Test] ROC-AUC: {baseline_metrics['auc_roc']:.4f} | PR-AUC: {baseline_metrics['pr_auc']:.4f} | F1: {baseline_metrics['f1_score']:.4f} | FP Cost: INR {baseline_metrics['false_positive_cost']:,.2f}")

    # 5. Train Primary Model (XGBoost)
    print("\n--- Training Primary Model (XGBoost) ---")
    neg_count = (y_train == 0).sum()
    pos_count = (y_train == 1).sum()
    scale_pos = max(1.0, float(neg_count / max(pos_count, 1)))

    xgb_clf = xgb.XGBClassifier(
        n_estimators=250,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        scale_pos_weight=scale_pos,
        random_state=42,
        eval_metric=["auc", "aucpr", "logloss"],
        early_stopping_rounds=25,
        tree_method="hist",
    )

    xgb_clf.fit(
        X_train,
        y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )

    # 6. Evaluate Primary Model on Held-out Test Set
    xgb_test_prob = xgb_clf.predict_proba(X_test)[:, 1]
    xgb_metrics = calculate_metrics(y_test, xgb_test_prob, amounts=test_amounts)
    print(f"[Primary Test] ROC-AUC: {xgb_metrics['auc_roc']:.4f} | PR-AUC: {xgb_metrics['pr_auc']:.4f} | F1: {xgb_metrics['f1_score']:.4f} | Precision: {xgb_metrics['precision']:.4f} | Recall: {xgb_metrics['recall']:.4f} | FPR: {xgb_metrics['false_positive_rate']:.4f} | FP Cost: INR {xgb_metrics['false_positive_cost']:,.2f}")

    # 7. SHAP TreeExplainer
    print("\n[*] Initializing SHAP TreeExplainer...")
    explainer = shap.TreeExplainer(xgb_clf)
    sample_shap_x = X_test.iloc[:500]
    sample_shap_values = explainer.shap_values(sample_shap_x)
    mean_abs_shap = np.abs(sample_shap_values).mean(axis=0)
    shap_importance = {
        col: float(val) for col, val in zip(FEATURE_COLUMNS, mean_abs_shap)
    }
    shap_importance = dict(sorted(shap_importance.items(), key=lambda x: x[1], reverse=True))

    xgb_feature_importance = {
        col: float(val) for col, val in zip(FEATURE_COLUMNS, xgb_clf.feature_importances_)
    }
    xgb_feature_importance = dict(sorted(xgb_feature_importance.items(), key=lambda x: x[1], reverse=True))

    # 8. Compute Curves
    fpr_arr, tpr_arr, roc_thresh = roc_curve(y_test, xgb_test_prob)
    prec_arr, rec_arr, pr_thresh = precision_recall_curve(y_test, xgb_test_prob)

    curves_payload = {
        "roc_curve": {
            "fpr": [round(float(x), 4) for x in fpr_arr[::max(1, len(fpr_arr)//50)]],
            "tpr": [round(float(x), 4) for x in tpr_arr[::max(1, len(tpr_arr)//50)]],
        },
        "pr_curve": {
            "precision": [round(float(x), 4) for x in prec_arr[::max(1, len(prec_arr)//50)]],
            "recall": [round(float(x), 4) for x in rec_arr[::max(1, len(rec_arr)//50)]],
        },
    }

    # 9. Save Artifacts
    full_metrics_payload = {
        "model_name": "RazorGuard XGBoost Risk Champion",
        "model_version": MODEL_VERSION,
        "model_type": "xgboost_classifier",
        "dataset_version": "synthetic_transactions_v1",
        "dataset_disclaimer": "The model is evaluated on a temporally held-out synthetic dataset designed to simulate identifiable payment-risk behaviors. These results demonstrate system capability but should not be interpreted as production fraud-detection performance.",
        "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset_size": n_total,
        "train_samples": len(df_train),
        "validation_samples": len(df_val),
        "test_samples": len(df_test),
        "feature_count": len(FEATURE_COLUMNS),
        "feature_list": FEATURE_COLUMNS,
        "primary_model_metrics": xgb_metrics,
        "baseline_model_metrics": baseline_metrics,
        "comparison": {
            "roc_auc_lift": round(xgb_metrics["auc_roc"] - baseline_metrics["auc_roc"], 4),
            "pr_auc_lift": round(xgb_metrics["pr_auc"] - baseline_metrics["pr_auc"], 4),
            "f1_lift": round(xgb_metrics["f1_score"] - baseline_metrics["f1_score"], 4),
            "fp_cost_reduction": round(baseline_metrics["false_positive_cost"] - xgb_metrics["false_positive_cost"], 2),
        },
        "hyperparameters": {
            "n_estimators": int(xgb_clf.n_estimators),
            "max_depth": int(xgb_clf.max_depth),
            "learning_rate": float(xgb_clf.learning_rate),
            "scale_pos_weight": float(scale_pos),
        },
    }

    with open(os.path.join(artifacts_dir, "metrics.json"), "w") as f:
        json.dump(full_metrics_payload, f, indent=2)

    with open(os.path.join(artifacts_dir, "confusion_matrix.json"), "w") as f:
        json.dump({
            "primary_model": xgb_metrics["confusion_matrix"],
            "baseline_model": baseline_metrics["confusion_matrix"],
        }, f, indent=2)

    with open(os.path.join(artifacts_dir, "feature_importance.json"), "w") as f:
        json.dump({
            "xgb_gain_importance": xgb_feature_importance,
            "shap_mean_abs_importance": shap_importance,
        }, f, indent=2)

    with open(os.path.join(artifacts_dir, "pr_roc_curves.json"), "w") as f:
        json.dump(curves_payload, f, indent=2)

    # 10. Serialize Model Bundles
    champion_bundle = {
        "model": xgb_clf,
        "feature_names": FEATURE_COLUMNS,
        "version": MODEL_VERSION,
        "metrics": xgb_metrics,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(champion_bundle, os.path.join(models_dir, "champion_model.joblib"))
    joblib.dump(baseline_clf, os.path.join(models_dir, "baseline_model.joblib"))

    print("\n[OK] Model training and evaluation completed successfully!")
    print(f"[OK] Champion bundle serialized to {os.path.join(models_dir, 'champion_model.joblib')}")
    print(f"[OK] Evaluation artifacts saved to {artifacts_dir}")

    return full_metrics_payload


if __name__ == "__main__":
    train_and_evaluate()
