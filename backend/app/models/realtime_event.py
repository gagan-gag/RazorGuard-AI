"""
RealtimeEvent — ORM model for the realtime_events table.

Stores each validated transaction event that enters the pipeline.
Intentionally separate from the existing transactions table to avoid
FK constraints (merchant_id, customer_id) that do not apply to
synthetic or webhook-sourced events.

Idempotency is enforced by the unique constraint on event_id at both
the application layer (EventService) and the database layer (UniqueConstraint).
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class RealtimeEvent(Base):
    __tablename__ = "realtime_events"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # ── Idempotency key ──────────────────────────────────────────────────────
    # Unique at the DB level as a second line of defence after EventService.
    event_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    transaction_id: Mapped[str] = mapped_column(String(64), nullable=False)

    # ── Event metadata ───────────────────────────────────────────────────────
    source: Mapped[str] = mapped_column(String(30), nullable=False)      # SIMULATION / RAZORPAY_TEST
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    scenario_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # ── Timestamps (UTC stored as naïve datetime — UTC assumed) ─────────────
    event_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # ── Payload (device_id and ip_address stripped before storage) ───────────
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)

    # ── Processing state ─────────────────────────────────────────────────────
    processing_status: Mapped[str] = mapped_column(String(30), default="received")
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_realtime_events_event_id", "event_id"),
        Index("ix_realtime_events_transaction_id", "transaction_id"),
        Index("ix_realtime_events_source", "source"),
        Index("ix_realtime_events_received_at", "received_at"),
        Index("ix_realtime_events_processing_status", "processing_status"),
        Index("ix_realtime_events_is_processed", "is_processed"),
    )

    def __repr__(self) -> str:
        return (
            f"<RealtimeEvent event_id={self.event_id!r} "
            f"source={self.source!r} status={self.processing_status!r}>"
        )
