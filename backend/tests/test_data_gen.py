"""
Tests for the synthetic data generator.
"""
import sys
import os
import pytest

# Ensure scripts directory is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from scripts.generate_data import generate_transactions, generate_merchants, generate_customers


def test_merchant_generation():
    merchants = generate_merchants(num_merchants=20)
    assert len(merchants) == 20
    assert "name" in merchants[0]
    assert "risk_tier" in merchants[0]
    assert merchants[0]["risk_tier"] in ["low", "standard", "high"]


def test_customer_generation():
    customers = generate_customers(num_customers=50)
    assert len(customers) == 50
    assert "customer_hash" in customers[0]
    assert len(customers[0]["customer_hash"]) == 64  # SHA-256


def test_synthetic_transactions_generation():
    # Test generation of a small sample for test suite speed
    df, merchants, customers = generate_transactions(num_transactions=500, suspicious_ratio=0.10)
    
    # Required schema checks
    required_cols = [
        "transaction_id",
        "merchant_id",
        "customer_id",
        "timestamp",
        "amount",
        "currency",
        "payment_method",
        "device_id",
        "ip_address",
        "country",
        "city",
        "merchant_category",
        "transaction_status",
        "customer_age_days",
        "previous_transaction_count",
        "previous_transaction_amount",
        "refund_count",
        "chargeback_count",
        "failed_attempts",
        "velocity_5m",
        "velocity_1h",
        "velocity_24h",
        "device_change",
        "location_change",
        "amount_deviation",
        "account_age",
        "historical_risk_score",
        "is_suspicious",
    ]
    for col in required_cols:
        assert col in df.columns, f"Missing required column: {col}"

    assert len(df) == 500
    assert df["is_suspicious"].sum() > 0  # Contains suspicious samples
    assert df["amount"].min() > 0  # Valid amounts
