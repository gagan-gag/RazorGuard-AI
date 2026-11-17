"""
RealtimePrediction — ORM model for the realtime_predictions table.

Stores ML risk output for each realtime event.
Defined in Milestone 1 so the table is created with the rest of the schema.
Populated by Milestone 2 (risk_stream.py).

JSON fields are stored as Text (not PostgreSQL JSON type) for SQLite compatibility.
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class RealtimePrediction(Base):
    __tablename__ = "realtime_predictions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    # Ties back to realtime_events.event_id (string FK — no DB-level FK constraint
    # so that SQLite + PostgreSQL both work without migration complexity)
    event_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    transaction_id: Mapped[str] = mapped_column(String(64), nullable=False)

    # ── ML output ────────────────────────────────────────────────────────────
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)   # 0–100
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)  # LOW/MEDIUM/HIGH/CRITICAL
    probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    requires_investigation: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_declined: Mapped[bool] = mapped_column(Boolean, default=False)

    # ── Explainability (stored as JSON text — compatible with SQLite) ─────────
    shap_values_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    feature_vector_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    top_factors_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── Provenance ────────────────────────────────────────────────────────────
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    feature_schema_version: Mapped[str] = mapped_column(String(10), default="v1")
    source: Mapped[str] = mapped_column(String(30), nullable=False, default="SIMULATION")

    # ── Performance metrics (measured, not estimated) ─────────────────────────
    ingestion_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    feature_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    inference_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    shap_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    scored_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_realtime_predictions_event_id", "event_id"),
        Index("ix_realtime_predictions_transaction_id", "transaction_id"),
        Index("ix_realtime_predictions_risk_level", "risk_level"),
        Index("ix_realtime_predictions_requires_investigation", "requires_investigation"),
        Index("ix_realtime_predictions_scored_at", "scored_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<RealtimePrediction event_id={self.event_id!r} "
            f"risk_level={self.risk_level!r} score={self.risk_score}>"
        )
