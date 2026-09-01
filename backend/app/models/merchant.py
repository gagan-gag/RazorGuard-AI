"""
Merchant model — represents a payment merchant on the platform.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(3), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Risk profile
    risk_tier: Mapped[str] = mapped_column(String(20), default="standard")  # low / standard / high
    monthly_volume: Mapped[float] = mapped_column(Float, default=0.0)
    avg_transaction_value: Mapped[float] = mapped_column(Float, default=0.0)
    chargeback_rate: Mapped[float] = mapped_column(Float, default=0.0)
    refund_rate: Mapped[float] = mapped_column(Float, default=0.0)
    total_transactions: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    flagged_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="merchant", lazy="dynamic"
    )
    policies: Mapped[list["Policy"]] = relationship(
        "Policy", back_populates="merchant", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_merchants_category", "category"),
        Index("ix_merchants_country", "country"),
        Index("ix_merchants_risk_tier", "risk_tier"),
        Index("ix_merchants_is_flagged", "is_flagged"),
    )

    def __repr__(self) -> str:
        return f"<Merchant id={self.id} name={self.name}>"
