"""
Tests for RiskFeaturePipeline
Verifies feature transformations, ratio calculations, and training/inference parity.
"""
import pytest
import pandas as pd
import numpy as np
from ml.features.feature_pipeline import RiskFeaturePipeline, FEATURE_COLUMNS


def test_feature_pipeline_columns_order():
    pipeline = RiskFeaturePipeline()
    sample = {
        "amount": 5000.0,
        "velocity_5m": 2,
        "velocity_1h": 5,
        "velocity_24h": 10,
        "account_age": 90,
        "customer_age_days": 90,
        "previous_transaction_count": 15,
        "previous_transaction_amount": 35000.0,
        "failed_attempts": 1,
        "refund_count": 0,
        "chargeback_count": 0,
        "device_change": False,
        "location_change": False,
        "payment_method": "upi",
        "merchant_category": "e-commerce",
        "merchant_risk_tier": "standard",
    }
    
    df_feat = pipeline.extract_features_from_dict(sample)
    assert list(df_feat.columns) == FEATURE_COLUMNS
    assert len(df_feat) == 1
    assert df_feat["amount"].iloc[0] == 5000.0
    assert df_feat["velocity_5m"].iloc[0] == 2.0
    assert df_feat["failed_payment_ratio"].iloc[0] > 0.0


def test_feature_pipeline_missing_columns_fallback():
    pipeline = RiskFeaturePipeline()
    # Minimal dict with almost everything missing
    minimal = {"amount": 250.0}
    df_feat = pipeline.extract_features_from_dict(minimal)
    
    assert list(df_feat.columns) == FEATURE_COLUMNS
    assert df_feat["amount"].iloc[0] == 250.0
    assert df_feat["velocity_5m"].iloc[0] == 0.0
    assert df_feat["device_change"].iloc[0] == 0.0
    assert not df_feat.isna().any().any()


def test_feature_pipeline_ratios():
    pipeline = RiskFeaturePipeline()
    sample = {
        "amount": 1000.0,
        "previous_transaction_count": 10,
        "failed_attempts": 2,
        "refund_count": 1,
        "chargeback_count": 1,
    }
    df_feat = pipeline.extract_features_from_dict(sample)
    # denominator is 10 + 1 = 11
    assert round(df_feat["failed_payment_ratio"].iloc[0], 4) == round(2.0 / 11.0, 4)
    assert round(df_feat["refund_ratio"].iloc[0], 4) == round(1.0 / 11.0, 4)
    assert round(df_feat["chargeback_ratio"].iloc[0], 4) == round(1.0 / 11.0, 4)
