"""
RazorGuard AI — Razorpay Test Mode Webhook Integration
Dedicated webhook endpoint verifying HMAC-SHA256 signatures, ensuring idempotency,
and ingesting test transactions into the real-time risk intelligence pipeline.

Official Documentation Reference:
https://razorpay.com/docs/webhooks/
"""
import hashlib
import hmac
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.models.webhook_receipt import WebhookReceipt
from app.realtime.event_processor import EventProcessor
from app.realtime.event_schema import (
    EventSource,
    TransactionEvent,
    TransactionEventPayload,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/webhook", tags=["Payment Gateway Webhooks"])

# Supported Razorpay payment event types
SUPPORTED_PAYMENT_EVENTS = {
    "payment.authorized",
    "payment.captured",
    "payment.failed",
    "order.paid",
}


def verify_razorpay_signature(raw_body: bytes, signature: str, secret: str) -> bool:
    """
    Verifies HMAC-SHA256 signature using constant-time comparison.
    Never logs the secret or sensitive headers.
    """
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@router.post("/razorpay")
async def handle_razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(None, alias="X-Razorpay-Signature"),
    x_razorpay_event_id: str = Header(None, alias="X-Razorpay-Event-Id"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    POST /api/webhook/razorpay

    Ingest an authenticated Razorpay Test Mode webhook delivery.

    Security & Safety:
    - Cryptographically verifies the raw payload using HMAC-SHA256 and RAZORPAY_WEBHOOK_SECRET.
    - Constant-time signature comparison prevents timing attacks.
    - Idempotently rejects duplicate deliveries via WebhookReceipt.
    - All actions remain strictly simulated (defensive risk intelligence only).
    """
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "razorguard_test_webhook_secret_2026")
    raw_body = await request.body()

    # 1. Cryptographic Signature Verification
    if not x_razorpay_signature or not verify_razorpay_signature(raw_body, x_razorpay_signature, secret):
        logger.warning("[Webhook] Signature verification failed.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook signature. Request rejected.",
        )

    # 2. Parse JSON payload safely
    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed JSON body: {exc}",
        )

    event_type = data.get("event", "unknown")
    event_id = x_razorpay_event_id or data.get("event_id") or data.get("id") or str(uuid.uuid4())

    # 3. Idempotency Check
    existing_receipt = (
        db.query(WebhookReceipt)
        .filter(WebhookReceipt.razorpay_event_id == event_id)
        .first()
    )
    if existing_receipt:
        logger.info(f"[Webhook] Duplicate delivery ignored: {event_id}")
        return {
            "status": "ignored",
            "message": "Duplicate webhook delivery previously processed.",
            "razorpay_event_id": event_id,
        }

    # 4. Check event type support
    if event_type not in SUPPORTED_PAYMENT_EVENTS:
        # Acknowledge receipt without processing unsupported non-payment events
        return {
            "status": "ignored",
            "message": f"Event type '{event_type}' not configured for risk scoring.",
            "razorpay_event_id": event_id,
        }

    # 5. Extract payment entity (amounts are in paise; convert to INR rupees)
    payload_obj = data.get("payload", {})
    payment_entity = payload_obj.get("payment", {}).get("entity", {})
    order_entity = payload_obj.get("order", {}).get("entity", {})

    raw_amount = payment_entity.get("amount") or order_entity.get("amount") or 10000.0
    amount_inr = round(float(raw_amount) / 100.0, 2)
    currency = payment_entity.get("currency", "INR")
    method = payment_entity.get("method", "upi").lower()
    if method not in {"upi", "card", "netbanking", "wallet", "bnpl"}:
        method = "card"

    # Notes / Merchant context
    notes = payment_entity.get("notes", {})
    merchant_cat = notes.get("merchant_category", "e-commerce")

    # 6. Build canonical TransactionEvent for real-time pipeline
    txn_event = TransactionEvent(
        event_id=f"rzp_evt_{event_id[:16]}",
        transaction_id=payment_entity.get("id") or f"pay_{uuid.uuid4().hex[:14]}",
        event_timestamp=datetime.now(timezone.utc),
        source=EventSource.RAZORPAY_TEST,
        is_synthetic=False,
        scenario_name="razorpay_test_webhook",
        payload=TransactionEventPayload(
            amount=amount_inr,
            currency=currency,
            payment_method=method,
            merchant_category=merchant_cat,
            merchant_risk_tier="standard",
            country="IN",
        ),
    )

    # 7. Execute real-time risk processing pipeline
    ingest_res, prediction = await EventProcessor.process_event(db, txn_event, broadcast=True)

    # 8. Record audit receipt
    receipt = WebhookReceipt(
        razorpay_event_id=event_id,
        event_type=event_type,
        payment_id=payment_entity.get("id"),
        order_id=payment_entity.get("order_id"),
        signature_valid=True,
        is_processed=True,
        processed_at=datetime.utcnow(),
        summary_json=json.dumps({
            "amount_inr": amount_inr,
            "currency": currency,
            "method": method,
            "risk_score": prediction.get("risk_score") if prediction else None,
            "risk_level": prediction.get("risk_level") if prediction else None,
        }),
    )
    db.add(receipt)
    db.commit()

    return {
        "status": "processed",
        "razorpay_event_id": event_id,
        "payment_id": payment_entity.get("id"),
        "amount_inr": amount_inr,
        "risk_evaluation": {
            "risk_score": prediction.get("risk_score") if prediction else None,
            "risk_level": prediction.get("risk_level") if prediction else None,
            "requires_investigation": prediction.get("requires_investigation") if prediction else False,
        },
    }
