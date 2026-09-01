"""
Transaction model — core entity for risk analysis (all data is synthetic).
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    String, Float, Integer, Boolean, DateTime, ForeignKey, Text, Index, Enum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base
import enum


class TransactionStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    declined = "declined"
    flagged = "flagged"
    reversed = "reversed"


class PaymentMethod(str, enum.Enum):
    card = "card"
    upi = "upi"
    netbanking = "netbanking"
    wallet = "wallet"
    bnpl = "bnpl"


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    transaction_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    # Foreign keys
    merchant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("merchants.id"), nullable=False
    )
    customer_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("customers.id"), nullable=False
    )

    # Transaction details
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Device / network context
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    country: Mapped[str | None] = mapped_column(String(3), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    merchant_category: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Customer history features (snapshot at transaction time)
    customer_age_days: Mapped[int] = mapped_column(Integer, default=0)
    previous_transaction_count: Mapped[int] = mapped_column(Integer, default=0)
    previous_transaction_amount: Mapped[float] = mapped_column(Float, default=0.0)
    refund_count: Mapped[int] = mapped_column(Integer, default=0)
    chargeback_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)

    # Velocity features
    velocity_5m: Mapped[int] = mapped_column(Integer, default=0)
    velocity_1h: Mapped[int] = mapped_column(Integer, default=0)
    velocity_24h: Mapped[int] = mapped_column(Integer, default=0)

    # Anomaly indicators
    device_change: Mapped[bool] = mapped_column(Boolean, default=False)
    location_change: Mapped[bool] = mapped_column(Boolean, default=False)
    amount_deviation: Mapped[float] = mapped_column(Float, default=0.0)
    account_age: Mapped[int] = mapped_column(Integer, default=0)
    historical_risk_score: Mapped[float] = mapped_column(Float, default=0.0)

    # Ground truth label (for synthetic data / model training)
    is_suspicious: Mapped[bool] = mapped_column(Boolean, default=False)
    suspicious_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    merchant: Mapped["Merchant"] = relationship("Merchant", back_populates="transactions")
    customer: Mapped["Customer"] = relationship("Customer", back_populates="transactions")
    risk_score: Mapped["RiskScore | None"] = relationship(
        "RiskScore", back_populates="transaction", uselist=False
    )
    investigation: Mapped["Investigation | None"] = relationship(
        "Investigation", back_populates="transaction", uselist=False
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="transaction", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_transactions_merchant_id", "merchant_id"),
        Index("ix_transactions_customer_id", "customer_id"),
        Index("ix_transactions_timestamp", "timestamp"),
        Index("ix_transactions_status", "status"),
        Index("ix_transactions_is_suspicious", "is_suspicious"),
        Index("ix_transactions_amount", "amount"),
    )

    def __repr__(self) -> str:
        return f"<Transaction ref={self.transaction_ref} amount={self.amount}>"
