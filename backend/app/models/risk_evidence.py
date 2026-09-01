"""
RiskEvidence model — individual evidence items attached to a risk score or investigation.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class RiskEvidence(Base):
    __tablename__ = "risk_evidences"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    risk_score_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("risk_scores.id"), nullable=True
    )
    investigation_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("investigations.id"), nullable=True
    )

    # Evidence details
    evidence_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g. velocity_anomaly, amount_anomaly, new_device, location_change,
    #      repeated_failures, refund_anomaly, chargeback_pattern, account_age_anomaly
    severity: Mapped[str] = mapped_column(String(20), default="medium")  # low/medium/high
    description: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)       # raw numeric value
    threshold: Mapped[float | None] = mapped_column(Float, nullable=True)   # threshold that was breached
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)

    is_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    risk_score: Mapped["RiskScore | None"] = relationship(
        "RiskScore", back_populates="evidences"
    )
    investigation: Mapped["Investigation | None"] = relationship(
        "Investigation", back_populates="evidences"
    )

    __table_args__ = (
        Index("ix_risk_evidences_evidence_type", "evidence_type"),
        Index("ix_risk_evidences_severity", "severity"),
    )

    def __repr__(self) -> str:
        return f"<RiskEvidence type={self.evidence_type} severity={self.severity}>"
