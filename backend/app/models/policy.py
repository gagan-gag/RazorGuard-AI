"""
Policy model — rule-based risk policies that can auto-approve/decline transactions.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text, JSON, Integer, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class Policy(Base):
    __tablename__ = "policies"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    merchant_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("merchants.id"), nullable=True
    )  # None = global policy

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    policy_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g. velocity_limit, amount_threshold, country_block, device_trust, chargeback_limit

    # Rule definition stored as JSON for flexibility
    conditions: Mapped[dict] = mapped_column(JSON, nullable=False)
    # e.g. {"field": "velocity_1h", "operator": ">", "value": 10}

    action: Mapped[str] = mapped_column(String(30), nullable=False)
    # e.g. auto_decline, flag_for_review, require_2fa, notify_merchant

    priority: Mapped[int] = mapped_column(Integer, default=100)  # lower = higher priority
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_global: Mapped[bool] = mapped_column(Boolean, default=False)

    # Stats
    times_triggered: Mapped[int] = mapped_column(Integer, default=0)
    last_triggered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    merchant: Mapped["Merchant | None"] = relationship("Merchant", back_populates="policies")
    actions: Mapped[list["Action"]] = relationship(
        "Action", back_populates="policy", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_policies_policy_type", "policy_type"),
        Index("ix_policies_is_active", "is_active"),
        Index("ix_policies_priority", "priority"),
    )

    def __repr__(self) -> str:
        return f"<Policy name={self.name} type={self.policy_type}>"
