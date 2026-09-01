"""
Tests for ML Inference Engine, Boundary Conditions & SHAP Explainability
"""
import pytest
from ml.inference.predict import RiskPredictor, get_risk_level


@pytest.mark.parametrize(
    "score,expected_tier",
    [
        (0, "LOW"),
        (15, "LOW"),
        (30, "LOW"),
        (31, "MEDIUM"),
        (45, "MEDIUM"),
        (60, "MEDIUM"),
        (61, "HIGH"),
        (70, "HIGH"),
        (80, "HIGH"),
        (81, "CRITICAL"),
        (90, "CRITICAL"),
        (100, "CRITICAL"),
    ],
)
def test_risk_level_exact_boundaries(score: int, expected_tier: str):
    """Verify strictly deterministic risk tier mapping across all boundary conditions."""
    assert get_risk_level(score) == expected_tier


def test_predictor_singleton():
    p1 = RiskPredictor.get_instance()
    p2 = RiskPredictor.get_instance()
    assert p1 is p2
    assert p1.model is not None
    assert p1.explainer is not None


def test_predictor_inference_output_format():
    predictor = RiskPredictor.get_instance()
    sample_txn = {
        "amount": 2500.0,
        "payment_method": "upi",
        "velocity_5m": 0,
        "velocity_1h": 1,
        "velocity_24h": 3,
        "account_age": 120,
        "customer_age_days": 120,
        "failed_attempts": 0,
        "refund_count": 0,
        "chargeback_count": 0,
        "device_change": False,
        "location_change": False,
        "amount_deviation": 0.2,
        "historical_risk_score": 0.04,
    }

    result = predictor.predict(sample_txn, top_k_factors=5)

    assert "probability" in result
    assert 0.0 <= result["probability"] <= 1.0
    assert "risk_score" in result
    assert 0 <= result["risk_score"] <= 100
    assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert "top_factors" in result
    assert len(result["top_factors"]) <= 5
    assert "shap_values" in result
    assert len(result["shap_values"]) == 19
    assert "explanation" in result
    assert isinstance(result["explanation"], str)

    # Verify SHAP factor structure
    for factor in result["top_factors"]:
        assert "feature" in factor
        assert "value" in factor
        assert "shap_value" in factor
        assert "contribution_points" in factor
        assert factor["direction"] in ["increases_risk", "decreases_risk"]
        assert "explanation" in factor
        assert isinstance(factor["explanation"], str)


def test_predictor_critical_risk_scenario():
    predictor = RiskPredictor.get_instance()
    fraud_txn = {
        "amount": 195000.0,
        "payment_method": "card",
        "velocity_5m": 15,
        "velocity_1h": 45,
        "velocity_24h": 120,
        "account_age": 1,
        "customer_age_days": 1,
        "failed_attempts": 8,
        "refund_count": 6,
        "chargeback_count": 4,
        "device_change": True,
        "location_change": True,
        "amount_deviation": 18.0,
        "historical_risk_score": 0.95,
        "merchant_risk_tier": "high",
        "merchant_category": "crypto_exchange",
    }

    result = predictor.predict(fraud_txn, top_k_factors=5)
    assert result["risk_score"] >= 81
    assert result["risk_level"] == "CRITICAL"
    assert result["requires_investigation"] is True
    assert result["auto_declined"] is True

    driver_features = [f["feature"] for f in result["top_factors"] if f["direction"] == "increases_risk"]
    assert len(driver_features) > 0
