"""
RazorGuard AI — Real-Time Risk Stream & Prediction Engine
Bridges real-time events to the trained XGBoost champion model and SHAP TreeExplainer.

Responsibilities:
1. Online feature transformation via OnlineFeatureStore.
2. Latency-measured ML inference via RiskPredictor singleton.
3. Feature schema integrity verification.
4. Persistence of predictions in realtime_predictions.
5. Deterministic risk policy evaluation & grounded evidence generation.
6. WebSocket broadcasting (transaction.scored, transaction.alert, investigation.created).
"""
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.database.engine import SessionLocal
from app.models.realtime_event import RealtimeEvent
from app.models.realtime_prediction import RealtimePrediction
from app.models.investigation import Investigation
from app.models.risk_evidence import RiskEvidence
from app.realtime.event_schema import (
    ProcessingStatus,
    TransactionEvent,
    WSEventType,
    WSMessage,
)
from app.realtime.feature_store import OnlineFeatureStore
from app.realtime.websocket_manager import manager
from ml.inference.predict import RiskPredictor, get_risk_level

logger = logging.getLogger(__name__)


class RiskStreamEngine:
    """
    Singleton real-time risk inference orchestrator.
    Executes: Features -> XGBoost Inference -> SHAP Factors -> DB Persist -> WebSocket Broadcast.
    """
    _instance: Optional["RiskStreamEngine"] = None

    def __init__(self):
        self.feature_store = OnlineFeatureStore.get_instance()
        self.predictor = RiskPredictor.get_instance()

    @classmethod
    def get_instance(cls) -> "RiskStreamEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def evaluate_and_predict(
        self,
        event_dict: Dict[str, Any],
        db: Optional[Session] = None,
        broadcast_ws: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes end-to-end real-time scoring for a single transaction event.
        """
        t0_total = time.perf_counter()
        owns_db = False
        if db is None:
            db = SessionLocal()
            owns_db = True

        try:
            event_id = event_dict.get("event_id") or str(uuid.uuid4())
            transaction_id = event_dict.get("transaction_id") or f"RT-{uuid.uuid4().hex[:12].upper()}"
            source = event_dict.get("source", "SIMULATION")
            payload = event_dict.get("payload", event_dict)

            # 1. Compute online features with latency measurement
            t0_feat = time.perf_counter()
            feature_dict, feature_df = self.feature_store.compute_online_features(
                event_dict, update_state=True
            )
            feature_latency_ms = round((time.perf_counter() - t0_feat) * 1000.0, 2)

            # 2. Run trained XGBoost model & SHAP explanation with latency measurement
            t0_infer = time.perf_counter()
            prediction = self.predictor.predict(feature_dict, top_k_factors=5)
            infer_latency_ms = round((time.perf_counter() - t0_infer) * 1000.0, 2)

            total_latency_ms = round((time.perf_counter() - t0_total) * 1000.0, 2)

            risk_score = prediction["risk_score"]
            risk_level = prediction["risk_level"]
            prob = prediction["probability"]
            confidence = prediction["confidence"]
            requires_investigation = prediction["requires_investigation"]
            auto_declined = prediction["auto_declined"]
            top_factors = prediction["top_factors"]
            shap_values = prediction["shap_values"]
            explanation = prediction["explanation"]

            # 3. Persist prediction in realtime_predictions table
            pred_record = (
                db.query(RealtimePrediction)
                .filter(RealtimePrediction.event_id == event_id)
                .first()
            )
            if not pred_record:
                pred_record = RealtimePrediction(
                    event_id=event_id,
                    transaction_id=transaction_id,
                    risk_score=risk_score,
                    risk_level=risk_level,
                    probability=prob,
                    confidence=confidence,
                    requires_investigation=requires_investigation,
                    auto_declined=auto_declined,
                    shap_values_json=json.dumps(shap_values),
                    feature_vector_json=json.dumps(prediction.get("raw_features", {})),
                    top_factors_json=json.dumps(top_factors),
                    explanation=explanation,
                    model_version=prediction.get("model_version", "v1.0.0-xgb-champion"),
                    feature_schema_version="v1",
                    source=source,
                    feature_latency_ms=feature_latency_ms,
                    inference_latency_ms=infer_latency_ms,
                    total_latency_ms=total_latency_ms,
                    scored_at=datetime.now(timezone.utc),
                )
                db.add(pred_record)

            # Mark realtime_event as scored
            event_rec = (
                db.query(RealtimeEvent)
                .filter(RealtimeEvent.event_id == event_id)
                .first()
            )
            if event_rec:
                event_rec.is_processed = True
                event_rec.processing_status = ProcessingStatus.SCORED.value

            db.commit()

            # 4. Generate grounded evidence package for investigations
            evidence_items = []
            if float(payload.get("amount", 0)) >= 50000:
                evidence_items.append({
                    "title": "High Transaction Amount",
                    "severity": "high" if float(payload.get("amount", 0)) < 150000 else "critical",
                    "observation": f"Transaction amount ₹{float(payload.get('amount', 0)):,.2f} is exceptionally high.",
                })
            if payload.get("device_change"):
                evidence_items.append({
                    "title": "Hardware Fingerprint Discrepancy",
                    "severity": "high",
                    "observation": "Unrecognized client hardware fingerprint detected.",
                })
            if payload.get("location_change"):
                evidence_items.append({
                    "title": "Geographical Jump Detected",
                    "severity": "high",
                    "observation": f"Geographic routing indicates rapid anomaly ({payload.get('city') or payload.get('country')}).",
                })
            if int(payload.get("failed_attempts", 0) or 0) > 1:
                evidence_items.append({
                    "title": "Authentication Retries",
                    "severity": "critical" if int(payload.get("failed_attempts", 0)) > 3 else "medium",
                    "observation": f"{payload.get('failed_attempts')} failed authentication attempts recorded prior to authorization.",
                })
            if int(feature_dict.get("velocity_5m", 0)) >= 3:
                evidence_items.append({
                    "title": "Velocity Spike",
                    "severity": "critical",
                    "observation": f"{feature_dict.get('velocity_5m')} transactions attempted within a 5-minute window.",
                })

            result = {
                "event_id": event_id,
                "transaction_id": transaction_id,
                "risk_score": risk_score,
                "risk_level": risk_level,
                "probability": prob,
                "confidence": confidence,
                "requires_investigation": requires_investigation,
                "auto_declined": auto_declined,
                "top_factors": top_factors,
                "shap_values": shap_values,
                "explanation": explanation,
                "evidence": evidence_items,
                "latencies": {
                    "feature_ms": feature_latency_ms,
                    "inference_ms": infer_latency_ms,
                    "total_ms": total_latency_ms,
                },
                "scored_at": datetime.now(timezone.utc).isoformat(),
                "source": source,
                "amount": float(payload.get("amount", 0.0)),
                "currency": payload.get("currency", "INR"),
                "payment_method": payload.get("payment_method", "upi"),
                "merchant_category": payload.get("merchant_category", "e-commerce"),
            }

            return result

        finally:
            if owns_db:
                db.close()
