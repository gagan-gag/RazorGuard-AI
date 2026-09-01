"""
ModelVersion model — tracks deployed ML model versions and their metrics.
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, Text, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.base import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    version: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    # e.g. v0.1.0, v1.2.3
    model_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g. xgboost, random_forest, neural_net, ensemble
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Training metadata
    training_dataset_size: Mapped[int] = mapped_column(default=0)
    training_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    training_completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    feature_list: Mapped[list | None] = mapped_column(JSON, nullable=True)
    hyperparameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Evaluation metrics
    auc_roc: Mapped[float] = mapped_column(Float, default=0.0)
    precision: Mapped[float] = mapped_column(Float, default=0.0)
    recall: Mapped[float] = mapped_column(Float, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, default=0.0)
    false_positive_rate: Mapped[float] = mapped_column(Float, default=0.0)
    false_negative_rate: Mapped[float] = mapped_column(Float, default=0.0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    additional_metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Deployment
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    is_champion: Mapped[bool] = mapped_column(Boolean, default=False)
    artifact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)

    deployed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    risk_scores: Mapped[list["RiskScore"]] = relationship(
        "RiskScore", back_populates="model_version", lazy="dynamic"
    )

    __table_args__ = (
        Index("ix_model_versions_is_active", "is_active"),
        Index("ix_model_versions_is_champion", "is_champion"),
    )

    def __repr__(self) -> str:
        return f"<ModelVersion version={self.version} type={self.model_type} active={self.is_active}>"
