"""
RazorGuard AI — ML Inference Service & Explainability Engine
Loads model + SHAP explainer once into memory (Singleton).
Transforms input, produces calibrated risk probability, 0-100 risk score, risk level,
and detailed SHAP-based human-readable factor explanations.
"""

import os
import sys
import threading
from typing import Any, Dict, List, Optional
import joblib
import numpy as np
import pandas as pd
import shap

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.features.feature_pipeline import RiskFeaturePipeline, FEATURE_COLUMNS

DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "ml", "models", "champion_model.joblib")


def get_risk_level(risk_score: int) -> str:
    """Classify 0-100 score into risk tiers."""
    if risk_score <= 30:
        return "LOW"
    elif risk_score <= 60:
        return "MEDIUM"
    elif risk_score <= 80:
        return "HIGH"
    else:
        return "CRITICAL"


def format_human_explanation(feature_name: str, value: Any, shap_val: float) -> str:
    """Generate concise, evidence-based explanation without chain-of-thought."""
    sign_str = f"+{abs(shap_val):.1f}" if shap_val > 0 else f"-{abs(shap_val):.1f}"
    
    if feature_name == "velocity_5m":
        if shap_val > 0.05:
            return f"Rapid transaction surge ({int(value)} txns in 5 min, {sign_str} risk)"
        return f"Normal 5-minute transaction velocity ({int(value)})"
        
    elif feature_name == "velocity_1h":
        if shap_val > 0.05:
            return f"Elevated 1-hour transaction volume ({int(value)} txns, {sign_str} risk)"
        return f"Normal 1-hour transaction velocity ({int(value)})"

    elif feature_name == "velocity_24h":
        if shap_val > 0.05:
            return f"High 24-hour transaction frequency ({int(value)} txns, {sign_str} risk)"
        return f"Typical 24-hour transaction frequency ({int(value)})"

    elif feature_name == "amount_deviation" or feature_name == "historical_amount_deviation":
        val_float = float(value)
        if shap_val > 0.05:
            return f"Unusual amount deviation ({val_float:+.2f}x historical baseline, {sign_str} risk)"
        return f"Transaction amount aligns with historical profile ({val_float:+.2f}x deviation)"

    elif feature_name == "device_change":
        if bool(value) and shap_val > 0.05:
            return f"Unrecognized device fingerprint detected ({sign_str} risk)"
        return "Known trusted device"

    elif feature_name == "location_change":
        if bool(value) and shap_val > 0.05:
            return f"Abrupt geographical or foreign IP location jump ({sign_str} risk)"
        return "Expected geographical location"

    elif feature_name == "failed_payment_ratio":
        val_pct = float(value) * 100
        if shap_val > 0.05:
            return f"High recent failed authorization ratio ({val_pct:.1f}%, {sign_str} risk)"
        return f"Low authorization failure rate ({val_pct:.1f}%)"

    elif feature_name == "chargeback_ratio":
        val_pct = float(value) * 100
        if shap_val > 0.05:
            return f"Elevated historical chargeback dispute rate ({val_pct:.1f}%, {sign_str} risk)"
        return "Clean chargeback history"

    elif feature_name == "refund_ratio":
        val_pct = float(value) * 100
        if shap_val > 0.05:
            return f"Elevated refund request frequency ({val_pct:.1f}%, {sign_str} risk)"
        return "Normal refund profile"

    elif feature_name == "account_age" or feature_name == "customer_age_days":
        val_days = int(value)
        if val_days <= 3 and shap_val > 0.05:
            return f"Brand new account with limited history ({val_days} days old, {sign_str} risk)"
        return f"Established account age ({val_days} days)"

    elif feature_name == "historical_risk_score":
        if float(value) >= 0.5 and shap_val > 0.05:
            return f"Customer historical risk rating is elevated ({float(value):.2f}, {sign_str} risk)"
        return f"Customer baseline risk rating is low ({float(value):.2f})"

    elif feature_name == "amount":
        if shap_val > 0.05:
            return f"High absolute payment value (INR {float(value):,.2f}, {sign_str} risk)"
        return f"Normal payment value (INR {float(value):,.2f})"

    elif feature_name == "merchant_risk_weight":
        if shap_val > 0.05:
            return f"High-risk merchant profile or elevated category risk ({sign_str} risk)"
        return "Trusted merchant tier"

    elif feature_name == "payment_method_risk_weight":
        if shap_val > 0.05:
            return f"Payment instrument profile carries higher risk weighting ({sign_str} risk)"
        return "Standard payment method"

    else:
        direction_text = "increases risk" if shap_val > 0 else "decreases risk"
        return f"{feature_name} = {value} ({direction_text}, {sign_str})"


class RiskPredictor:
    """
    Singleton thread-safe risk inference and SHAP explainability engine.
    """
    _instance: Optional["RiskPredictor"] = None
    _lock = threading.Lock()

    def __init__(self, model_path: str = DEFAULT_MODEL_PATH):
        self.model_path = model_path
        self.pipeline = RiskFeaturePipeline()
        self.model = None
        self.explainer = None
        self.version = "v1.0.0-xgb-champion"
        self._load_model()

    @classmethod
    def get_instance(cls, model_path: str = DEFAULT_MODEL_PATH) -> "RiskPredictor":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls(model_path=model_path)
            return cls._instance

    def _load_model(self):
        """Loads serialized XGBoost model and initializes SHAP TreeExplainer."""
        if not os.path.exists(self.model_path):
            print(f"[!] Warning: Model file not found at {self.model_path}. Running training on demand...")
            from ml.training.train import train_and_evaluate
            train_and_evaluate()

        bundle = joblib.load(self.model_path)
        if isinstance(bundle, dict):
            self.model = bundle["model"]
            self.version = bundle.get("version", "v1.0.0-xgb-champion")
        else:
            self.model = bundle

        self.explainer = shap.TreeExplainer(self.model)
        print(f"[OK] RiskPredictor loaded {self.version} with SHAP TreeExplainer")

    def predict(self, transaction_data: Dict[str, Any], top_k_factors: int = 5) -> Dict[str, Any]:
        """
        Run end-to-end risk evaluation and explainability for a single transaction.
        """
        # 1. Feature extraction
        X = self.pipeline.extract_features_from_dict(transaction_data)

        # 2. Predict probability
        prob = float(self.model.predict_proba(X)[0, 1])

        # 3. 0-100 integer risk score
        risk_score = int(round(prob * 100))
        risk_score = max(0, min(100, risk_score))

        # 4. Risk Level
        risk_level = get_risk_level(risk_score)

        # 5. SHAP values calculation
        shap_vals = self.explainer.shap_values(X)[0]

        factors = []
        for i, col in enumerate(FEATURE_COLUMNS):
            val = X.iloc[0][col]
            s_val = float(shap_vals[i])
            direction = "increases_risk" if s_val > 0 else "decreases_risk"
            point_impact = round(s_val * 10, 1)
            
            factors.append({
                "feature": col,
                "value": float(val) if isinstance(val, (int, float, np.number)) else str(val),
                "shap_value": round(s_val, 4),
                "contribution_points": point_impact,
                "direction": direction,
                "explanation": format_human_explanation(col, val, s_val),
            })

        # Rank factors: Top positive contributors first, then negative contributors
        significant_risk_drivers = sorted(
            [f for f in factors if f["direction"] == "increases_risk" and f["shap_value"] > 0.05],
            key=lambda x: abs(x["shap_value"]),
            reverse=True,
        )
        mitigating_factors = sorted(
            [f for f in factors if f["direction"] == "decreases_risk"],
            key=lambda x: abs(x["shap_value"]),
            reverse=True,
        )

        top_factors = (significant_risk_drivers + mitigating_factors)[:top_k_factors]

        # Concise multi-factor summary string
        if significant_risk_drivers:
            summary_reasons = [f["explanation"] for f in significant_risk_drivers[:3]]
            explanation_summary = f"Risk Score {risk_score}/100 ({risk_level}). Primary risk drivers: " + "; ".join(summary_reasons)
        else:
            explanation_summary = f"Risk Score {risk_score}/100 ({risk_level}). Transaction exhibits low baseline risk with verified identity, normal velocity, and trusted location."

        return {
            "probability": round(prob, 4),
            "risk_score": risk_score,
            "risk_level": risk_level,
            "model_version": self.version,
            "requires_investigation": risk_level in ["HIGH", "CRITICAL"],
            "auto_declined": risk_level == "CRITICAL" or risk_score >= 85,
            "confidence": round(1.0 - abs(prob - 0.5) * 0.1, 3),
            "top_factors": top_factors,
            "shap_values": {col: round(float(shap_vals[i]), 4) for i, col in enumerate(FEATURE_COLUMNS)},
            "explanation": explanation_summary,
            "raw_features": X.iloc[0].to_dict(),
        }
