"""
RazorGuard AI — Real-Time Event Schema
Validated transaction event models for the real-time ingestion pipeline.

Design principles:
- event_id is the idempotency key (UUID, caller-generated or auto-assigned)
- device_id and ip_address are accepted but stripped before storage
- Timestamps are always normalised to UTC
- WebSocket message envelope carries no secrets or sensitive payment data
"""
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator


# ─────────────────────────────────────────────────────────────────────────────
# Enumerations
# ─────────────────────────────────────────────────────────────────────────────

class EventSource(str, Enum):
    SIMULATION = "SIMULATION"
    RAZORPAY_TEST = "RAZORPAY_TEST"


class ProcessingStatus(str, Enum):
    RECEIVED = "received"
    PROCESSING = "processing"
    SCORED = "scored"
    FAILED = "failed"
    DUPLICATE = "duplicate"


class WSEventType(str, Enum):
    TRANSACTION_RECEIVED = "transaction.received"
    TRANSACTION_SCORED = "transaction.scored"
    TRANSACTION_ALERT = "transaction.alert"
    INVESTIGATION_CREATED = "investigation.created"
    INVESTIGATION_UPDATED = "investigation.updated"
    SYSTEM_STATUS = "system.status"
    HEARTBEAT = "heartbeat"


# ─────────────────────────────────────────────────────────────────────────────
# Transaction payload (mirrors RiskPredictRequest field set)
# ─────────────────────────────────────────────────────────────────────────────

class TransactionEventPayload(BaseModel):
    """
    Core transaction fields required for feature extraction.
    Exactly mirrors the inputs expected by RiskFeaturePipeline.transform().
    """
    amount: float = Field(..., gt=0, description="Transaction amount in INR — must be positive")
    currency: str = Field(default="INR", max_length=3)
    payment_method: str = Field(default="upi")
    merchant_category: Optional[str] = Field(default="e-commerce")
    merchant_risk_tier: Optional[str] = Field(default="standard")
    merchant_chargeback_rate: Optional[float] = Field(default=0.005, ge=0.0, le=1.0)
    merchant_refund_rate: Optional[float] = Field(default=0.02, ge=0.0, le=1.0)
    customer_age_days: Optional[int] = Field(default=30, ge=0)
    account_age: Optional[int] = Field(default=None, ge=0)
    previous_transaction_count: Optional[int] = Field(default=5, ge=0)
    previous_transaction_amount: Optional[float] = Field(default=5000.0, ge=0.0)
    historical_transaction_count: Optional[int] = Field(default=None, ge=0)
    historical_risk_score: Optional[float] = Field(default=0.05, ge=0.0, le=1.0)
    refund_count: Optional[int] = Field(default=0, ge=0)
    chargeback_count: Optional[int] = Field(default=0, ge=0)
    failed_attempts: Optional[int] = Field(default=0, ge=0)
    velocity_5m: Optional[int] = Field(default=0, ge=0)
    velocity_1h: Optional[int] = Field(default=0, ge=0)
    velocity_24h: Optional[int] = Field(default=1, ge=0)
    device_change: Optional[bool] = Field(default=False)
    location_change: Optional[bool] = Field(default=False)
    amount_deviation: Optional[float] = Field(default=0.0)
    historical_amount_deviation: Optional[float] = Field(default=None)
    country: Optional[str] = Field(default="IN", max_length=3)
    city: Optional[str] = Field(default=None, max_length=100)
    # Accepted for validation but stripped before storage — never logged
    device_id: Optional[str] = Field(default=None, max_length=64)
    ip_address: Optional[str] = Field(default=None, max_length=45)

    @field_validator("payment_method")
    @classmethod
    def validate_payment_method(cls, v: str) -> str:
        allowed = {"upi", "card", "netbanking", "wallet", "bnpl"}
        if v.lower() not in allowed:
            raise ValueError(f"payment_method must be one of {sorted(allowed)}, got '{v}'")
        return v.lower()

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.upper()


# ─────────────────────────────────────────────────────────────────────────────
# Canonical event envelope
# ─────────────────────────────────────────────────────────────────────────────

class TransactionEvent(BaseModel):
    """
    Top-level validated event envelope for a transaction entering the pipeline.
    event_id is the idempotency key — the same event_id is processed at most once.
    """
    event_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique event identifier used for idempotency",
    )
    transaction_id: str = Field(
        default_factory=lambda: f"RT-{uuid.uuid4().hex[:12].upper()}",
        description="Business-level transaction reference",
    )
    event_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the originating event",
    )
    source: EventSource = Field(default=EventSource.SIMULATION)
    is_synthetic: bool = Field(
        default=True,
        description="True for simulated events; False for real webhook events",
    )
    scenario_name: Optional[str] = Field(
        default=None,
        description="Named scenario for deterministic testing (e.g. 'critical_fraud')",
    )
    payload: TransactionEventPayload

    @field_validator("event_timestamp", mode="before")
    @classmethod
    def ensure_utc(cls, v: Any) -> datetime:
        if isinstance(v, str):
            v = datetime.fromisoformat(v)
        if isinstance(v, datetime):
            if v.tzinfo is None:
                return v.replace(tzinfo=timezone.utc)
            return v.astimezone(timezone.utc)
        return v


# ─────────────────────────────────────────────────────────────────────────────
# HTTP request / response models
# ─────────────────────────────────────────────────────────────────────────────

class TransactionEventRequest(BaseModel):
    """
    HTTP request body for POST /api/realtime/events.
    Caller may supply event_id for idempotency; it is auto-generated if omitted.
    """
    event_id: Optional[str] = Field(
        default=None,
        description="Caller-provided event ID for idempotency. Auto-generated if omitted.",
    )
    transaction_id: Optional[str] = Field(default=None)
    event_timestamp: Optional[datetime] = Field(default=None)
    source: EventSource = Field(default=EventSource.SIMULATION)
    is_synthetic: bool = Field(default=True)
    scenario_name: Optional[str] = Field(default=None)
    payload: TransactionEventPayload

    def to_event(self) -> TransactionEvent:
        """Construct a canonical TransactionEvent, generating missing identifiers."""
        return TransactionEvent(
            event_id=self.event_id or str(uuid.uuid4()),
            transaction_id=self.transaction_id or f"RT-{uuid.uuid4().hex[:12].upper()}",
            event_timestamp=self.event_timestamp or datetime.now(timezone.utc),
            source=self.source,
            is_synthetic=self.is_synthetic,
            scenario_name=self.scenario_name,
            payload=self.payload,
        )


class EventIngestResponse(BaseModel):
    """HTTP response from POST /api/realtime/events."""
    event_id: str
    transaction_id: str
    is_duplicate: bool
    processing_status: str
    received_at: datetime
    message: str


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket message envelope
# ─────────────────────────────────────────────────────────────────────────────

class WSMessage(BaseModel):
    """
    Standard WebSocket message envelope.
    IMPORTANT: data payload must never contain API keys, webhook secrets,
    full IP addresses, device fingerprints, or sensitive payment credentials.
    """
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: WSEventType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Dict[str, Any] = Field(default_factory=dict)
