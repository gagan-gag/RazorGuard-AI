"""
Customer model — represents a payer/customer (all data is synthetic).
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    # Synthetic / anonymised identifiers
    customer_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    country: Mapped[str] = mapped_column(String(3), nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    account_age_days: Mapped[int] = mapped_column(Integer, default=0)

    # Behaviour stats (updated by aggregation jobs)
    total_transactions: Mapped[int] = mapped_column(Integer, default=0)
    total_spend: Mapped[float] = mapped_column(Float, default=0.0)
    avg_transaction_amount: Mapped[float] = mapped_column(Float, default=0.0)
    refund_count: Mapped[int] = mapped_column(Integer, default=0)
    chargeback_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    unique_devices: Mapped[int] = mapped_column(Integer, default=1)
    unique_countries: Mapped[int] = mapped_column(Integer, default=1)

    # Risk
    historical_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="customer", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_customers_country", "country"),
        Index("ix_customers_historical_risk_score", "historical_risk_score"),
        Index("ix_customers_is_blocked", "is_blocked"),
    )

    def __repr__(self) -> str:
        return f"<Customer id={self.id} hash={self.customer_hash[:8]}...>"
