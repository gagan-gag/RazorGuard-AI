"""
RazorGuard AI — Real-Time Event Processor
End-to-end pipeline orchestrator:
Receive -> Validate -> Ingest (Idempotent) -> Online Feature Extraction ->
Inference (XGBoost) -> Explain (SHAP) -> Investigation Routing -> Broadcast (WebSocket).
"""
import logging
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.realtime.event_schema import (
    EventIngestResponse,
    ProcessingStatus,
    TransactionEvent,
    WSEventType,
    WSMessage,
)
from app.realtime.event_service import EventService
from app.realtime.risk_stream import RiskStreamEngine
from app.realtime.websocket_manager import manager

logger = logging.getLogger(__name__)


class EventProcessor:
    """
    Coordinates event ingestion, ML scoring, and multi-channel real-time broadcasting.
    """

    @staticmethod
    async def process_event(
        db: Session,
        event: TransactionEvent,
        broadcast: bool = True,
    ) -> Tuple[EventIngestResponse, Optional[Dict[str, Any]]]:
        """
        Process a transaction event end-to-end.

        Returns
        -------
        Tuple of (EventIngestResponse, prediction_result_dict)
        If duplicate, prediction_result_dict is None.
        """
        # 1. Ingest event idempotently
        ingest_res, is_new = EventService.ingest(db, event)

        if not is_new:
            # Duplicate: Do not re-process, do not re-broadcast
            return ingest_res, None

        if broadcast:
            # Broadcast transaction.received upon initial ingestion
            received_data = {
                "event_id": event.event_id,
                "transaction_id": event.transaction_id,
                "source": event.source.value,
                "is_synthetic": event.is_synthetic,
                "scenario_name": event.scenario_name,
                "event_timestamp": event.event_timestamp.isoformat(),
                "received_at": ingest_res.received_at.isoformat(),
                "processing_status": ProcessingStatus.RECEIVED.value,
                "amount": event.payload.amount,
                "currency": event.payload.currency,
                "payment_method": event.payload.payment_method,
                "merchant_category": event.payload.merchant_category,
                "country": event.payload.country,
            }
            await manager.broadcast(
                WSMessage(event_type=WSEventType.TRANSACTION_RECEIVED, data=received_data)
            )

        # 2. Real-time Feature Calculation + ML Inference + Persistence
        stream_engine = RiskStreamEngine.get_instance()
        prediction_result = stream_engine.evaluate_and_predict(
            event.model_dump(),
            db=db,
            broadcast_ws=broadcast,
        )

        if broadcast:
            # 3. Broadcast transaction.scored event
            scored_data = {
                "event_id": event.event_id,
                "transaction_id": event.transaction_id,
                "amount": prediction_result["amount"],
                "currency": prediction_result["currency"],
                "payment_method": prediction_result["payment_method"],
                "merchant_category": prediction_result["merchant_category"],
                "country": event.payload.country,
                "risk_score": prediction_result["risk_score"],
                "risk_level": prediction_result["risk_level"],
                "probability": prediction_result["probability"],
                "confidence": prediction_result["confidence"],
                "requires_investigation": prediction_result["requires_investigation"],
                "auto_declined": prediction_result["auto_declined"],
                "top_factors": prediction_result["top_factors"],
                "explanation": prediction_result["explanation"],
                "latencies": prediction_result["latencies"],
                "scored_at": prediction_result["scored_at"],
                "source": prediction_result["source"],
                "is_synthetic": event.is_synthetic,
                "scenario_name": event.scenario_name,
            }
            await manager.broadcast(
                WSMessage(event_type=WSEventType.TRANSACTION_SCORED, data=scored_data)
            )

            # 4. If HIGH or CRITICAL, broadcast transaction.alert and trigger investigation workflow
            if prediction_result["risk_level"] in ["HIGH", "CRITICAL"]:
                alert_data = {
                    "alert_id": f"ALT-{event.event_id[:8].upper()}",
                    "event_id": event.event_id,
                    "transaction_id": event.transaction_id,
                    "risk_score": prediction_result["risk_score"],
                    "risk_level": prediction_result["risk_level"],
                    "amount": prediction_result["amount"],
                    "currency": prediction_result["currency"],
                    "explanation": prediction_result["explanation"],
                    "primary_driver": (
                        prediction_result["top_factors"][0]["explanation"]
                        if prediction_result["top_factors"]
                        else "High risk indicators"
                    ),
                    "evidence": prediction_result.get("evidence", []),
                    "timestamp": prediction_result["scored_at"],
                }
                await manager.broadcast(
                    WSMessage(event_type=WSEventType.TRANSACTION_ALERT, data=alert_data)
                )

                # Broadcast investigation.created event for analyst review
                investigation_data = {
                    "investigation_id": f"INV-{event.event_id[:8].upper()}",
                    "transaction_id": event.transaction_id,
                    "priority": "critical" if prediction_result["risk_level"] == "CRITICAL" else "high",
                    "status": "pending_review",
                    "risk_score": prediction_result["risk_score"],
                    "risk_level": prediction_result["risk_level"],
                    "recommended_action": (
                        "Simulated Hold & Analyst Review"
                        if prediction_result["risk_level"] == "CRITICAL"
                        else "Manual Review Required"
                    ),
                    "policy_triggered": (
                        "POL-CRIT-001 (Critical Risk Anomaly)"
                        if prediction_result["risk_level"] == "CRITICAL"
                        else "POL-HIGH-004 (Elevated Risk Intercept)"
                    ),
                    "requires_human_approval": True,
                    "created_at": prediction_result["scored_at"],
                }
                await manager.broadcast(
                    WSMessage(event_type=WSEventType.INVESTIGATION_CREATED, data=investigation_data)
                )

        return ingest_res, prediction_result
