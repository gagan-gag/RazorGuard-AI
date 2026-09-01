"""
RiskScore model — stores ML model output for each transaction.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    transaction_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transactions.id"), unique=True, nullable=False
    )
    model_version_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("model_versions.id"), nullable=True
    )

    # Score output
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)          # 0.0 – 1.0
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)       # low/medium/high/critical
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    # Top features / SHAP values (stored as JSON for explainability)
    feature_importance: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    shap_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Flags
    requires_investigation: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_declined: Mapped[bool] = mapped_column(Boolean, default=False)

    scored_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    transaction: Mapped["Transaction"] = relationship(
        "Transaction", back_populates="risk_score"
    )
    model_version: Mapped["ModelVersion | None"] = relationship(
        "ModelVersion", back_populates="risk_scores"
    )
    evidences: Mapped[list["RiskEvidence"]] = relationship(
        "RiskEvidence", back_populates="risk_score", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_risk_scores_risk_level", "risk_level"),
        Index("ix_risk_scores_risk_score", "risk_score"),
        Index("ix_risk_scores_requires_investigation", "requires_investigation"),
        Index("ix_risk_scores_scored_at", "scored_at"),
    )

    def __repr__(self) -> str:
        return f"<RiskScore score={self.risk_score:.3f} level={self.risk_level}>"
