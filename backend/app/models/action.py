"""
Action model — simulated enforcement actions taken on transactions/merchants.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class Action(Base):
    __tablename__ = "actions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    investigation_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("investigations.id"), nullable=True
    )
    policy_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("policies.id"), nullable=True
    )

    action_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g. block_customer, flag_merchant, decline_transaction,
    #      require_manual_review, send_alert, freeze_account

    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # e.g. transaction, merchant, customer
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)

    triggered_by: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g. ai_agent, policy_engine, human_analyst

    status: Mapped[str] = mapped_column(String(20), default="pending")
    # pending / executed / failed / rolled_back

    # Simulation note — no real money/accounts are affected
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)

    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    investigation: Mapped["Investigation | None"] = relationship(
        "Investigation", back_populates="actions"
    )
    policy: Mapped["Policy | None"] = relationship(
        "Policy", back_populates="actions"
    )

    __table_args__ = (
        Index("ix_actions_action_type", "action_type"),
        Index("ix_actions_status", "status"),
        Index("ix_actions_target_type", "target_type"),
    )

    def __repr__(self) -> str:
        return f"<Action type={self.action_type} status={self.status}>"
