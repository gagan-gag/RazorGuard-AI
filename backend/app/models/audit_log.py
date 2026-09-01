"""
AuditLog model — immutable record of every system action for compliance.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    transaction_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transactions.id"), nullable=True
    )

    # Who / what triggered this log entry
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    # e.g. system, ai_agent, analyst_id, policy_engine
    actor_type: Mapped[str] = mapped_column(String(30), nullable=False)
    # e.g. system / human / ai

    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    # e.g. transaction.flagged, investigation.opened, action.executed,
    #      model.scored, policy.triggered, human.reviewed

    entity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)
    before_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)

    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    transaction: Mapped["Transaction | None"] = relationship(
        "Transaction", back_populates="audit_logs"
    )

    __table_args__ = (
        Index("ix_audit_logs_event_type", "event_type"),
        Index("ix_audit_logs_actor", "actor"),
        Index("ix_audit_logs_entity_type_id", "entity_type", "entity_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog event={self.event_type} actor={self.actor}>"
