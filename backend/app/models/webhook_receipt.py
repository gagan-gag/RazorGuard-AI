"""
WebhookReceipt — ORM model for webhook_event_receipts table.
Records incoming Razorpay webhook deliveries to ensure cryptographic verification
auditability and idempotent deduplication.
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class WebhookReceipt(Base):
    __tablename__ = "webhook_event_receipts"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # Razorpay event identifier (header or payload 'event_id')
    razorpay_event_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payment_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    order_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Signature verification audit
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    received_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Sanitized non-sensitive summary
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_webhook_receipts_event_id", "razorpay_event_id"),
        Index("ix_webhook_receipts_event_type", "event_type"),
        Index("ix_webhook_receipts_payment_id", "payment_id"),
        Index("ix_webhook_receipts_received_at", "received_at"),
    )

    def __repr__(self) -> str:
        return f"<WebhookReceipt id={self.razorpay_event_id} type={self.event_type} valid={self.signature_valid}>"
