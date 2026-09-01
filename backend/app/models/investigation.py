"""
Investigation model — AI-driven investigation case for a risky transaction.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    transaction_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transactions.id"), unique=True, nullable=False
    )

    # Status lifecycle: open → in_review → escalated → resolved → closed
    status: Mapped[str] = mapped_column(String(30), default="open")
    priority: Mapped[str] = mapped_column(String(20), default="medium")  # low/medium/high/critical
    assigned_to: Mapped[str | None] = mapped_column(String(100), nullable=True)  # analyst id or "ai_agent"

    # AI Investigation output
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_recommendation: Mapped[str | None] = mapped_column(String(50), nullable=True)  # approve/decline/escalate
    ai_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    ai_reasoning: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Human review
    human_decision: Mapped[str | None] = mapped_column(String(50), nullable=True)
    human_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Resolution
    resolution: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    opened_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    transaction: Mapped["Transaction"] = relationship(
        "Transaction", back_populates="investigation"
    )
    evidences: Mapped[list["RiskEvidence"]] = relationship(
        "RiskEvidence", back_populates="investigation", lazy="dynamic"
    )
    actions: Mapped[list["Action"]] = relationship(
        "Action", back_populates="investigation", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_investigations_status", "status"),
        Index("ix_investigations_priority", "priority"),
        Index("ix_investigations_opened_at", "opened_at"),
    )

    def __repr__(self) -> str:
        return f"<Investigation id={self.id} status={self.status}>"
