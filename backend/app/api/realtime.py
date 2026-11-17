"""
RazorGuard AI — Real-Time Event API & WebSocket Router

Endpoints
---------
WS   /api/realtime/ws              Live event stream for dashboard clients
POST /api/realtime/events          Ingest a validated transaction event
GET  /api/realtime/status          Pipeline and WebSocket status
GET  /api/realtime/transactions    Paginated list of ingested events
GET  /api/realtime/alerts          Recent HIGH/CRITICAL predictions

Design rules (enforced here):
- Duplicate event_id → 200 with is_duplicate=True; never re-processed or re-broadcast.
- WebSocket broadcast fires only after successful novel insertion.
- No secrets, device_id, ip_address, or sensitive payment credentials in any broadcast.
- Existing /api/* endpoints are unaffected.
"""
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.models.realtime_event import RealtimeEvent
from app.models.realtime_prediction import RealtimePrediction
from app.realtime.event_schema import (
    EventIngestResponse,
    EventSource,
    ProcessingStatus,
    TransactionEventRequest,
    WSEventType,
    WSMessage,
)
from app.realtime.event_service import EventService
from app.realtime.websocket_manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/realtime", tags=["Real-Time Pipeline"])


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket endpoint
# ─────────────────────────────────────────────────────────────────────────────

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """
    WS /api/realtime/ws

    Live event stream.  Each connected client receives:
      - Immediate system.status welcome message on connect.
      - transaction.received for every new unique event ingested.
      - transaction.scored / transaction.alert (Milestone 2+).
      - Heartbeats every 30 s.

    Client may send {"type": "ping"} to receive a pong heartbeat in response.
    """
    connection_id = str(uuid.uuid4())
    await manager.connect(websocket, connection_id)

    # Welcome message — sent only to this client
    await manager.send_to(
        connection_id,
        WSMessage(
            event_type=WSEventType.SYSTEM_STATUS,
            data={
                "status": "connected",
                "connection_id": connection_id,
                "server_time": datetime.now(timezone.utc).isoformat(),
                "connected_clients": manager.connection_count,
                "milestone": "M1-WebSocket-Infrastructure",
            },
        ),
    )

    try:
        while True:
            # Keep the connection alive; handle client-initiated messages.
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                if msg.get("type") == "ping":
                    await manager.send_to(
                        connection_id,
                        WSMessage(
                            event_type=WSEventType.HEARTBEAT,
                            data={
                                "type": "pong",
                                "server_time": datetime.now(timezone.utc).isoformat(),
                            },
                        ),
                    )
            except (json.JSONDecodeError, Exception):
                # Malformed client messages are silently ignored
                pass
    except WebSocketDisconnect:
        await manager.disconnect(connection_id)
    except Exception as exc:
        logger.warning(f"[WS] Unexpected error for {connection_id}: {exc}")
        await manager.disconnect(connection_id)


# ─────────────────────────────────────────────────────────────────────────────
# Event ingestion
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/events", response_model=EventIngestResponse)
async def ingest_event(
    request: TransactionEventRequest,
    db: Session = Depends(get_db),
) -> EventIngestResponse:
    """
    POST /api/realtime/events

    Ingest one validated transaction event into the real-time pipeline.

    Idempotency:
      If event_id has already been received, returns HTTP 200 with
      is_duplicate=True.  The event is NOT re-processed or re-broadcast.

    Sensitive data:
      device_id and ip_address are stripped before database storage.
      They do not appear in any log message or WebSocket broadcast.

    On success (is_duplicate=False):
      Broadcasts a transaction.received message to all connected WebSocket clients.
      Prediction (risk_score, SHAP) is added in Milestone 2.
    """
    event = request.to_event()

    response, is_new = EventService.ingest(db, event)

    if is_new:
        # Build a broadcast payload — no secrets, no raw PII
        ws_data = {
            "event_id": event.event_id,
            "transaction_id": event.transaction_id,
            "source": event.source.value,
            "is_synthetic": event.is_synthetic,
            "scenario_name": event.scenario_name,
            "event_timestamp": event.event_timestamp.isoformat(),
            "received_at": response.received_at.isoformat(),
            "processing_status": ProcessingStatus.RECEIVED.value,
            # Safe subset of payload fields
            "amount": event.payload.amount,
            "currency": event.payload.currency,
            "payment_method": event.payload.payment_method,
            "merchant_category": event.payload.merchant_category,
            "country": event.payload.country,
        }
        await manager.broadcast(
            WSMessage(event_type=WSEventType.TRANSACTION_RECEIVED, data=ws_data)
        )

    return response


# ─────────────────────────────────────────────────────────────────────────────
# Status
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/status")
async def get_realtime_status(db: Session = Depends(get_db)) -> dict:
    """
    GET /api/realtime/status

    Returns current WebSocket connection count and pipeline event statistics.
    All counters are live database reads — not cached or estimated.
    """
    total_events = db.query(RealtimeEvent).count()
    processed = (
        db.query(RealtimeEvent)
        .filter(RealtimeEvent.is_processed == True)  # noqa: E712
        .count()
    )
    failed = (
        db.query(RealtimeEvent)
        .filter(RealtimeEvent.processing_status == ProcessingStatus.FAILED.value)
        .count()
    )

    since = datetime.now(timezone.utc) - timedelta(seconds=60)
    # SQLite stores naïve datetimes; compare with naïve UTC
    since_naive = since.replace(tzinfo=None)
    recent = (
        db.query(RealtimeEvent)
        .filter(RealtimeEvent.received_at >= since_naive)
        .count()
    )

    return {
        "websocket": {
            "connected_clients": manager.connection_count,
            "endpoint": "/api/realtime/ws",
        },
        "pipeline": {
            "total_events_received": total_events,
            "events_processed": processed,
            "events_failed": failed,
            # Note: duplicates are rejected and NOT stored; this is intentional.
            # They are logged server-side. Count reflects stored unique events.
            "events_last_60s": recent,
        },
        "server_time": datetime.now(timezone.utc).isoformat(),
        "milestone": "M1-WebSocket-Infrastructure",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Realtime transactions list
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/transactions")
def list_realtime_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    source: Optional[str] = Query(None, description="SIMULATION or RAZORPAY_TEST"),
    db: Session = Depends(get_db),
) -> dict:
    """
    GET /api/realtime/transactions

    Paginated list of ingested realtime events (most recent first).
    The returned payload does not include device_id or ip_address
    (stripped at ingestion time).
    """
    query = db.query(RealtimeEvent)
    if source:
        query = query.filter(RealtimeEvent.source == source.upper())

    total = query.count()
    offset = (page - 1) * page_size
    items = (
        query.order_by(desc(RealtimeEvent.received_at))
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "event_id": r.event_id,
                "transaction_id": r.transaction_id,
                "source": r.source,
                "is_synthetic": r.is_synthetic,
                "scenario_name": r.scenario_name,
                "event_timestamp": (
                    r.event_timestamp.isoformat() if r.event_timestamp else None
                ),
                "received_at": (
                    r.received_at.isoformat() if r.received_at else None
                ),
                "processing_status": r.processing_status,
                "is_duplicate": r.is_duplicate,
                "is_processed": r.is_processed,
                # payload_json was already stripped of sensitive fields at ingest
                "payload": json.loads(r.payload_json) if r.payload_json else {},
            }
            for r in items
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# Realtime alerts
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/alerts")
def list_realtime_alerts(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    """
    GET /api/realtime/alerts

    Returns recent HIGH and CRITICAL realtime predictions.
    This endpoint returns data only after Milestone 2 (risk_stream) is active.
    """
    alerts = (
        db.query(RealtimePrediction)
        .filter(RealtimePrediction.risk_level.in_(["HIGH", "CRITICAL"]))
        .order_by(desc(RealtimePrediction.scored_at))
        .limit(limit)
        .all()
    )

    return {
        "total": len(alerts),
        "items": [
            {
                "event_id": p.event_id,
                "transaction_id": p.transaction_id,
                "risk_score": p.risk_score,
                "risk_level": p.risk_level,
                "probability": p.probability,
                "requires_investigation": p.requires_investigation,
                "auto_declined": p.auto_declined,
                "explanation": p.explanation,
                "scored_at": p.scored_at.isoformat() if p.scored_at else None,
                "source": p.source,
            }
            for p in alerts
        ],
        "note": "Populated after Milestone 2 (risk_stream) is active.",
    }
