"""
Integration tests for Risk API endpoints, Financial Metrics, and Demo Cases
"""
import pytest
from datetime import datetime, timezone
from app.models.merchant import Merchant
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.models.model_version import ModelVersion
from app.api.risk import DEMO_CASES


def test_get_model_metrics(client):
    response = client.get("/api/model/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert "auc_roc" in data
    assert "precision" in data
    assert "recall" in data
    assert "f1_score" in data
    assert "false_positive_rate" in data
    assert "false_negative_rate" in data
    assert "accuracy" in data
    assert "training_dataset_size" in data
    assert data["training_dataset_size"] >= 50000

    # Verify False Positive Financial Impact Metrics
    assert "false_positives" in data
    assert "false_negatives" in data
    assert "false_positive_cost" in data
    assert "avg_false_positive_amount" in data
    assert "max_false_positive_amount" in data
    assert "false_negative_exposure" in data
    assert "true_positive_detected_value" in data
    assert "dataset_disclaimer" in data
    assert isinstance(data["false_positive_cost"], float)
    assert data["false_positives"] >= 0


def test_post_risk_predict_endpoint(client):
    payload = {
        "amount": 2500.0,
        "payment_method": "upi",
        "velocity_5m": 0,
        "velocity_1h": 1,
        "velocity_24h": 3,
        "account_age": 150,
        "failed_attempts": 0,
        "refund_count": 0,
        "chargeback_count": 0,
        "device_change": False,
        "location_change": False,
        "amount_deviation": 0.1,
    }
    response = client.post("/api/risk/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert 0 <= data["risk_score"] <= 100
    assert data["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert "top_factors" in data
    assert len(data["top_factors"]) > 0
    assert "shap_values" in data
    assert "explanation" in data


def test_get_transaction_risk_endpoint(client, db_session):
    # Create merchant, customer, and transaction
    merchant = Merchant(
        name="Test Merchant",
        category="e-commerce",
        country="IN",
        email="merchant@test.in",
        risk_tier="standard",
    )
    customer = Customer(
        customer_hash="cust_hash_123",
        country="IN",
        account_age_days=120,
    )
    db_session.add(merchant)
    db_session.add(customer)
    db_session.commit()

    txn = Transaction(
        transaction_ref="TXN_TEST_RISK_001",
        merchant_id=merchant.id,
        customer_id=customer.id,
        amount=1500.0,
        currency="INR",
        payment_method="upi",
        status="pending",
        timestamp=datetime.now(timezone.utc),
        velocity_5m=0,
        velocity_1h=1,
        velocity_24h=2,
        amount_deviation=0.0,
        device_change=False,
        location_change=False,
    )
    db_session.add(txn)
    db_session.commit()

    response = client.get(f"/api/transactions/{txn.id}/risk")
    assert response.status_code == 200
    data = response.json()
    assert data["transaction_id"] == txn.id
    assert 0 <= data["risk_score"] <= 100
    assert data["risk_level"] == "LOW"
    assert "top_factors" in data
    assert len(data["top_factors"]) > 0


def test_all_demo_cases_deterministic_tiers(client):
    demo_resp = client.get("/api/risk/demo-cases")
    assert demo_resp.status_code == 200
    demo_cases = demo_resp.json()["demo_cases"]
    assert len(demo_cases) >= 5

    results = {}
    for demo in demo_cases:
        res = client.post("/api/risk/predict", json=demo["payload"])
        assert res.status_code == 200
        data = res.json()
        results[demo["id"]] = data

    # 1. Verify DEMO_LOW is LOW (0-30)
    assert results["demo_low"]["risk_score"] <= 30
    assert results["demo_low"]["risk_level"] == "LOW"
    assert results["demo_low"]["requires_investigation"] is False

    # 2. Verify DEMO_MEDIUM is MEDIUM (31-60)
    assert 31 <= results["demo_medium"]["risk_score"] <= 60
    assert results["demo_medium"]["risk_level"] == "MEDIUM"

    # 3. Verify DEMO_HIGH is HIGH (61-80)
    assert 61 <= results["demo_high"]["risk_score"] <= 80
    assert results["demo_high"]["risk_level"] == "HIGH"
    assert results["demo_high"]["requires_investigation"] is True

    # 4. Verify DEMO_CRITICAL is CRITICAL (81-100)
    assert 81 <= results["demo_critical"]["risk_score"] <= 100
    assert results["demo_critical"]["risk_level"] == "CRITICAL"
    assert results["demo_critical"]["requires_investigation"] is True
    assert results["demo_critical"]["auto_declined"] is True

    # 5. Verify DEMO_LEGIT_HIGH_VALUE handles false positive with LOW risk
    assert results["demo_legit_high_value"]["risk_score"] <= 30
    assert results["demo_legit_high_value"]["risk_level"] == "LOW"
    assert results["demo_legit_high_value"]["requires_investigation"] is False
