"""
RazorGuard AI — Feature Engineering Pipeline
Leakage-Safe, Reusable Feature Pipeline for Batch Training and Live Inference.
"""
from typing import Any, Dict, List, Union
import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "amount",
    "velocity_5m",
    "velocity_1h",
    "velocity_24h",
    "amount_deviation",
    "historical_amount_deviation",
    "account_age",
    "customer_age_days",
    "historical_transaction_count",
    "historical_risk_score",
    "failed_payment_ratio",
    "refund_ratio",
    "chargeback_ratio",
    "device_change",
    "location_change",
    "merchant_risk_weight",
    "merchant_chargeback_rate",
    "merchant_refund_rate",
    "payment_method_risk_weight",
]

MERCHANT_TIER_RISK_MAP = {
    "low": 0.1,
    "standard": 0.5,
    "high": 0.9,
}

MERCHANT_CATEGORY_RISK_MAP = {
    "utilities": 0.1,
    "food_delivery": 0.2,
    "e-commerce": 0.4,
    "saas": 0.4,
    "travel": 0.6,
    "digital_goods": 0.7,
    "gaming": 0.8,
    "crypto_exchange": 0.95,
}

PAYMENT_METHOD_RISK_MAP = {
    "upi": 0.3,
    "netbanking": 0.4,
    "card": 0.5,
    "wallet": 0.6,
    "bnpl": 0.7,
}


def _get_series(df: pd.DataFrame, col: str, default_val: Any) -> pd.Series:
    """Helper to safely extract a Series from DataFrame with default fallback."""
    if col in df.columns and df[col].notna().any():
        return df[col]
    return pd.Series(default_val, index=df.index)


class RiskFeaturePipeline:
    """
    Feature transformation pipeline ensuring exact parity between training and live inference.
    """

    def __init__(self, feature_columns: List[str] = None):
        self.feature_columns = feature_columns or FEATURE_COLUMNS

    def extract_features_from_dict(self, record: Dict[str, Any]) -> pd.DataFrame:
        """
        Transform a single transaction dictionary or Pydantic model into a model-ready DataFrame.
        """
        df = pd.DataFrame([record])
        return self.transform(df)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform a raw DataFrame into ML feature matrix.
        Performs derived feature calculations, ratio calculations with safe division,
        and categorical encoding.
        """
        X = pd.DataFrame(index=df.index)

        # 1. Base numeric amounts & velocities
        X["amount"] = _get_series(df, "amount", 0.0).astype(float)
        X["velocity_5m"] = _get_series(df, "velocity_5m", 0).fillna(0).astype(float)
        X["velocity_1h"] = _get_series(df, "velocity_1h", 0).fillna(0).astype(float)
        X["velocity_24h"] = _get_series(df, "velocity_24h", 0).fillna(0).astype(float)

        # 2. Deviations
        if "amount_deviation" in df.columns and df["amount_deviation"].notna().any():
            X["amount_deviation"] = df["amount_deviation"].fillna(0.0).astype(float)
        else:
            X["amount_deviation"] = 0.0

        if "historical_amount_deviation" in df.columns and df["historical_amount_deviation"].notna().any():
            X["historical_amount_deviation"] = df["historical_amount_deviation"].fillna(0.0).astype(float)
        else:
            prev_cnt = _get_series(df, "previous_transaction_count", 0).fillna(0).astype(float)
            prev_amt = _get_series(df, "previous_transaction_amount", 0.0).fillna(0.0).astype(float)
            avg_prev = np.where(prev_cnt > 0, prev_amt / np.maximum(prev_cnt, 1), X["amount"])
            X["historical_amount_deviation"] = np.where(
                avg_prev > 0, (X["amount"] - avg_prev) / np.maximum(avg_prev, 1.0), 0.0
            )

        # 3. Ages & counts
        has_acc = "account_age" in df.columns and df["account_age"].notna().any()
        has_cust = "customer_age_days" in df.columns and df["customer_age_days"].notna().any()

        if has_acc and has_cust:
            X["account_age"] = df["account_age"].fillna(0).astype(float)
            X["customer_age_days"] = df["customer_age_days"].fillna(0).astype(float)
        elif has_acc:
            val = df["account_age"].fillna(0).astype(float)
            X["account_age"] = val
            X["customer_age_days"] = val
        elif has_cust:
            val = df["customer_age_days"].fillna(0).astype(float)
            X["account_age"] = val
            X["customer_age_days"] = val
        else:
            X["account_age"] = 0.0
            X["customer_age_days"] = 0.0

        has_hist = "historical_transaction_count" in df.columns and df["historical_transaction_count"].notna().any()
        has_prev = "previous_transaction_count" in df.columns and df["previous_transaction_count"].notna().any()
        if has_hist:
            X["historical_transaction_count"] = df["historical_transaction_count"].fillna(0).astype(float)
        elif has_prev:
            X["historical_transaction_count"] = df["previous_transaction_count"].fillna(0).astype(float)
        else:
            X["historical_transaction_count"] = 0.0

        X["historical_risk_score"] = _get_series(df, "historical_risk_score", 0.0).fillna(0.0).astype(float)

        # 4. Ratios (safe division against historical transaction count + 1)
        prev_total = np.maximum(X["historical_transaction_count"] + 1.0, 1.0)
        failed_cnt = _get_series(df, "failed_attempts", 0).fillna(0).astype(float)
        refund_cnt = _get_series(df, "refund_count", 0).fillna(0).astype(float)
        cb_cnt = _get_series(df, "chargeback_count", 0).fillna(0).astype(float)

        if "failed_payment_ratio" in df.columns and df["failed_payment_ratio"].notna().any():
            X["failed_payment_ratio"] = df["failed_payment_ratio"].fillna(0.0).astype(float)
        else:
            X["failed_payment_ratio"] = (failed_cnt / prev_total).clip(0.0, 10.0)

        if "refund_ratio" in df.columns and df["refund_ratio"].notna().any():
            X["refund_ratio"] = df["refund_ratio"].fillna(0.0).astype(float)
        else:
            X["refund_ratio"] = (refund_cnt / prev_total).clip(0.0, 10.0)

        if "chargeback_ratio" in df.columns and df["chargeback_ratio"].notna().any():
            X["chargeback_ratio"] = df["chargeback_ratio"].fillna(0.0).astype(float)
        else:
            X["chargeback_ratio"] = (cb_cnt / prev_total).clip(0.0, 10.0)

        # 5. Device & Location Change Flags (binary 0/1)
        X["device_change"] = _get_series(df, "device_change", False).astype(bool).astype(float)
        X["location_change"] = _get_series(df, "location_change", False).astype(bool).astype(float)

        # 6. Merchant Risk Features
        if "merchant_risk_weight" in df.columns and df["merchant_risk_weight"].notna().any():
            X["merchant_risk_weight"] = df["merchant_risk_weight"].fillna(0.5).astype(float)
        else:
            tier_s = _get_series(df, "merchant_risk_tier", "standard").astype(str).str.lower()
            cat_s = _get_series(df, "merchant_category", "e-commerce").astype(str).str.lower()
            tier_weights = tier_s.map(MERCHANT_TIER_RISK_MAP).fillna(0.5)
            cat_weights = cat_s.map(MERCHANT_CATEGORY_RISK_MAP).fillna(0.4)
            X["merchant_risk_weight"] = 0.5 * tier_weights + 0.5 * cat_weights

        X["merchant_chargeback_rate"] = _get_series(df, "merchant_chargeback_rate", 0.005).fillna(0.005).astype(float)
        X["merchant_refund_rate"] = _get_series(df, "merchant_refund_rate", 0.02).fillna(0.02).astype(float)

        # 7. Payment Method Risk Weight
        pm_series = _get_series(df, "payment_method", "upi").astype(str).str.lower()
        X["payment_method_risk_weight"] = pm_series.map(PAYMENT_METHOD_RISK_MAP).fillna(0.4).astype(float)

        # Ensure all expected columns are present in exact order
        for col in self.feature_columns:
            if col not in X.columns:
                X[col] = 0.0

        return X[self.feature_columns]
