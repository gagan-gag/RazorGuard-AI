"""
Integration & Unit Tests for Real-Time Pipeline:
- Online Feature Parity with offline RiskFeaturePipeline
- Sliding Window Velocity Calculations
- Privacy-Preserving HMAC Device & Location Change Detection
- RiskStream Inference Engine & SHAP Evidence
- Synthetic Transaction Generator Controls & Scenarios
- Razorpay Test Mode Webhook Signature Verification & Idempotency
"""
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone

import pytest

from app.models.realtime_event import RealtimeEvent
from app.models.realtime_prediction import RealtimePrediction
from app.models.webhook_receipt import WebhookReceipt
from app.realtime.event_generator import TransactionGenerator
from app.realtime.event_processor import EventProcessor
from app.realtime.event_schema import (
    EventSource,
    TransactionEvent,
    TransactionEventPayload,
)
from app.realtime.feature_store import OnlineFeatureStore, hash_telemetry
from app.realtime.risk_stream import RiskStreamEngine
from ml.features.feature_pipeline import FEATURE_COLUMNS, RiskFeaturePipeline


# ═══════════════════════════════════════════════════════════════════════════════
# 1. Online Feature Parity Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestOnlineFeatureParity:

    def setup_method(self):
        OnlineFeatureStore.get_instance().reset()

    def test_feature_columns_and_ordering_exact_match(self):
        store = OnlineFeatureStore.get_instance()
        event_dict = {
            "amount": 2500.0,
            "payment_method": "upi",
            "merchant_category": "food_delivery",
            "merchant_risk_tier": "low",
        }
        _, df = store.compute_online_features(event_dict, update_state=False)
        assert list(df.columns) == FEATURE_COLUMNS
        assert len(df.columns) == 19

    def test_online_offline_mathematical_parity(self):
        """Verifies that an offline record transformed directly equals online store calculation."""
        store = OnlineFeatureStore.get_instance()
        offline_pipeline = RiskFeaturePipeline()

        record = {
            "amount": 4500.0,
            "payment_method": "card",
            "merchant_category": "e-commerce",
            "merchant_risk_tier": "standard",
            "customer_age_days": 180,
            "previous_transaction_count": 25,
            "previous_transaction_amount": 75000.0,
            "historical_risk_score": 0.04,
            "failed_attempts": 1,
            "refund_count": 0,
            "chargeback_count": 0,
            "velocity_5m": 0,
            "velocity_1h": 1,
            "velocity_24h": 3,
            "device_change": False,
            "location_change": False,
            "amount_deviation": 0.5,
        }

        offline_df = offline_pipeline.extract_features_from_dict(record)
        _, online_df = store.compute_online_features(record, update_state=False)

        for col in FEATURE_COLUMNS:
            offline_val = float(offline_df.iloc[0][col])
            online_val = float(online_df.iloc[0][col])
            assert abs(offline_val - online_val) < 1e-4, f"Mismatch on {col}: offline={offline_val}, online={online_val}"

    def test_sliding_velocity_accumulation(self):
        store = OnlineFeatureStore.get_instance()
        cust_id = "cust_velocity_test"
        now = time.time()

        # Send 3 transactions within 2 minutes
        for i in range(3):
            store.compute_online_features({
                "customer_id": cust_id,
                "amount": 1000.0,
                "event_timestamp": datetime.fromtimestamp(now - 120 + i * 30, tz=timezone.utc),
            }, update_state=True)

        # 4th transaction at now
        features, _ = store.compute_online_features({
            "customer_id": cust_id,
            "amount": 1000.0,
            "event_timestamp": datetime.fromtimestamp(now, tz=timezone.utc),
        }, update_state=False)

        assert features["velocity_5m"] == 3
        assert features["velocity_1h"] == 3
        assert features["velocity_24h"] == 3

    def test_privacy_preserving_device_change_detection(self):
        store = OnlineFeatureStore.get_instance()
        cust_id = "cust_device_test"
        now = time.time()

        # First txn on trusted device
        store.compute_online_features({
            "customer_id": cust_id,
            "amount": 500.0,
            "device_id": "phone_device_trusted",
            "event_timestamp": datetime.fromtimestamp(now - 60, tz=timezone.utc),
        }, update_state=True)

        # Same trusted device -> device_change should be False
        f1, _ = store.compute_online_features({
            "customer_id": cust_id,
            "amount": 500.0,
            "device_id": "phone_device_trusted",
            "event_timestamp": datetime.fromtimestamp(now, tz=timezone.utc),
        }, update_state=False)
        assert f1["device_change"] is False

        # New unrecognised device -> device_change should be True
        f2, _ = store.compute_online_features({
            "customer_id": cust_id,
            "amount": 500.0,
            "device_id": "laptop_device_new_unseen",
            "event_timestamp": datetime.fromtimestamp(now, tz=timezone.utc),
        }, update_state=False)
        assert f2["device_change"] is True

    def test_raw_telemetry_not_exposed_in_cleartext(self):
        h1 = hash_telemetry("my_secret_device_id_12345")
        assert h1 is not None
        assert "my_secret_device" not in h1
        assert len(h1) == 16


# ═══════════════════════════════════════════════════════════════════════════════
# 2. Risk Stream Inference Engine Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestRiskStreamEngine:

    def test_evaluate_and_predict_returns_full_metadata(self, db_session):
        engine = RiskStreamEngine.get_instance()
        event_dict = {
            "event_id": str(uuid.uuid4()),
            "transaction_id": "RT-PRED-TEST-001",
            "source": "SIMULATION",
            "payload": {
                "amount": 1850.0,
                "payment_method": "upi",
                "merchant_category": "food_delivery",
            },
        }

        result = engine.evaluate_and_predict(event_dict, db=db_session, broadcast_ws=False)
        assert 0 <= result["risk_score"] <= 100
        assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert 0.0 <= result["probability"] <= 1.0
        assert len(result["top_factors"]) <= 5
        assert len(result["shap_values"]) == 19
        assert "latencies" in result
        assert result["latencies"]["total_ms"] > 0

    def test_critical_fraud_scores_in_critical_tier(self, db_session):
        engine = RiskStreamEngine.get_instance()
        critical_event = {
            "event_id": str(uuid.uuid4()),
            "transaction_id": "RT-CRIT-001",
            "payload": {
                "amount": 185000.0,
                "payment_method": "card",
                "merchant_category": "crypto_exchange",
                "merchant_risk_tier": "high",
                "merchant_chargeback_rate": 0.035,
                "merchant_refund_rate": 0.07,
                "customer_age_days": 2,
                "account_age": 2,
                "previous_transaction_count": 1,
                "previous_transaction_amount": 1200.0,
                "historical_transaction_count": 1,
                "historical_risk_score": 0.88,
                "failed_attempts": 6,
                "refund_count": 5,
                "chargeback_count": 3,
                "velocity_5m": 12,
                "velocity_1h": 35,
                "velocity_24h": 90,
                "device_change": True,
                "location_change": True,
                "amount_deviation": 14.5,
                "country": "RU",
                "city": "Moscow",
            },
        }
        res = engine.evaluate_and_predict(critical_event, db=db_session, broadcast_ws=False)
        assert res["risk_score"] >= 81
        assert res["risk_level"] == "CRITICAL"
        assert res["requires_investigation"] is True
        assert res["auto_declined"] is True
        assert len(res["evidence"]) > 0

    def test_legit_high_value_false_positive_prevention(self, db_session):
        engine = RiskStreamEngine.get_instance()
        legit_event = {
            "event_id": str(uuid.uuid4()),
            "transaction_id": "RT-LEGIT-001",
            "payload": {
                "amount": 85000.0,
                "payment_method": "netbanking",
                "merchant_category": "saas",
                "merchant_risk_tier": "low",
                "merchant_chargeback_rate": 0.002,
                "merchant_refund_rate": 0.01,
                "customer_age_days": 800,
                "account_age": 800,
                "previous_transaction_count": 60,
                "previous_transaction_amount": 4800000.0,
                "historical_transaction_count": 60,
                "historical_risk_score": 0.01,
                "failed_attempts": 0,
                "refund_count": 0,
                "chargeback_count": 0,
                "velocity_5m": 0,
                "velocity_1h": 0,
                "velocity_24h": 1,
                "device_change": False,
                "location_change": False,
                "amount_deviation": 0.06,
                "country": "IN",
                "city": "Mumbai",
            },
        }
        res = engine.evaluate_and_predict(legit_event, db=db_session, broadcast_ws=False)
        assert res["risk_score"] <= 30
        assert res["risk_level"] == "LOW"
        assert res["requires_investigation"] is False


# ═══════════════════════════════════════════════════════════════════════════════
# 3. Synthetic Event Generator Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestTransactionGenerator:

    def test_generator_lifecycle(self):
        gen = TransactionGenerator.get_instance()
        gen.stop()

        # Start
        s1 = gen.start(rate_tps=2.0, scenario="normal")
        assert s1["is_running"] is True
        assert s1["is_paused"] is False
        assert s1["current_rate_tps"] == 2.0
        assert s1["current_scenario"] == "normal"

        # Pause
        s2 = gen.pause()
        assert s2["is_paused"] is True

        # Resume
        s3 = gen.resume()
        assert s3["is_paused"] is False

        # Reconfigure
        s4 = gen.configure(rate_tps=5.0, scenario="suspicious_high_value")
        assert s4["current_rate_tps"] == 5.0
        assert s4["current_scenario"] == "suspicious_high_value"

        # Stop
        s5 = gen.stop()
        assert s5["is_running"] is False

    def test_scenario_payload_shapes(self):
        gen = TransactionGenerator.get_instance()
        for scenario in ["normal", "suspicious_high_value", "velocity_burst", "legit_high_value", "location_hop", "auth_failure_storm"]:
            payload = gen.generate_single_payload(scenario=scenario)
            assert "amount" in payload
            assert payload["amount"] > 0
            assert "payment_method" in payload
            assert "merchant_category" in payload


# ═══════════════════════════════════════════════════════════════════════════════
# 4. Razorpay Test Mode Webhook Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestRazorpayWebhook:

    def test_webhook_valid_signature_accepted(self, client):
        secret = "razorguard_test_webhook_secret_2026"
        payload_data = {
            "entity": "event",
            "account_id": "acc_test_razorguard",
            "event": "payment.authorized",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_test_001",
                        "amount": 250000,  # 2500.00 INR in paise
                        "currency": "INR",
                        "status": "authorized",
                        "method": "upi",
                        "notes": {"merchant_category": "e-commerce"},
                    }
                }
            }
        }
        raw_body = json.dumps(payload_data).encode("utf-8")
        signature = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()

        resp = client.post(
            "/api/webhook/razorpay",
            content=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": signature,
                "X-Razorpay-Event-Id": f"evt_rzp_test_{uuid.uuid4().hex[:8]}",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "processed"
        assert data["amount_inr"] == 2500.00
        assert "risk_evaluation" in data
        assert 0 <= data["risk_evaluation"]["risk_score"] <= 100

    def test_webhook_invalid_signature_rejected_400(self, client):
        payload_data = {"event": "payment.authorized", "payload": {}}
        raw_body = json.dumps(payload_data).encode("utf-8")

        resp = client.post(
            "/api/webhook/razorpay",
            content=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": "invalid_signature_hex_digest_12345",
            },
        )
        assert resp.status_code == 400
        assert "Invalid webhook signature" in resp.json()["detail"]

    def test_webhook_missing_signature_rejected_400(self, client):
        resp = client.post(
            "/api/webhook/razorpay",
            json={"event": "payment.authorized"},
        )
        assert resp.status_code == 400

    def test_webhook_duplicate_delivery_idempotent(self, client):
        secret = "razorguard_test_webhook_secret_2026"
        event_id = f"evt_dup_{uuid.uuid4().hex[:8]}"
        payload_data = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_dup_001",
                        "amount": 100000,
                        "currency": "INR",
                        "method": "card",
                    }
                }
            }
        }
        raw_body = json.dumps(payload_data).encode("utf-8")
        signature = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()

        headers = {
            "Content-Type": "application/json",
            "X-Razorpay-Signature": signature,
            "X-Razorpay-Event-Id": event_id,
        }

        # 1st delivery
        r1 = client.post("/api/webhook/razorpay", content=raw_body, headers=headers)
        assert r1.status_code == 200
        assert r1.json()["status"] == "processed"

        # 2nd duplicate delivery
        r2 = client.post("/api/webhook/razorpay", content=raw_body, headers=headers)
        assert r2.status_code == 200
        assert r2.json()["status"] == "ignored"
        assert "Duplicate" in r2.json()["message"]


# ═══════════════════════════════════════════════════════════════════════════════
# 5. Simulation Endpoints HTTP API Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestSimulationEndpoints:

    def test_simulation_start_pause_resume_stop_endpoints(self, client):
        # Stop first if running
        client.post("/api/realtime/simulation/stop")

        # Start
        r_start = client.post("/api/realtime/simulation/start", json={"rate_tps": 3.0, "scenario": "normal"})
        assert r_start.status_code == 200
        assert r_start.json()["is_running"] is True

        # Status
        r_status = client.get("/api/realtime/simulation/status")
        assert r_status.status_code == 200
        assert r_status.json()["current_rate_tps"] == 3.0

        # Pause
        r_pause = client.post("/api/realtime/simulation/pause")
        assert r_pause.status_code == 200
        assert r_pause.json()["is_paused"] is True

        # Resume
        r_resume = client.post("/api/realtime/simulation/resume")
        assert r_resume.status_code == 200
        assert r_resume.json()["is_paused"] is False

        # Config
        r_conf = client.post("/api/realtime/simulation/config", json={"rate_tps": 1.5, "scenario": "mixed"})
        assert r_conf.status_code == 200
        assert r_conf.json()["current_rate_tps"] == 1.5

        # Stop
        r_stop = client.post("/api/realtime/simulation/stop")
        assert r_stop.status_code == 200
        assert r_stop.json()["is_running"] is False
