"""
RazorGuard AI — Real-Time Event Ingestion Service
Provides idempotent persistence of validated TransactionEvents.

Idempotency guarantee:
  An event_id is inserted into realtime_events at most once regardless of
  concurrent or repeated submissions.

  Two guards are layered:
    1. Pre-insert SELECT: catches the common case with a single DB round-trip.
    2. IntegrityError catch: handles the race condition where two concurrent
       requests pass the SELECT simultaneously and one loses the INSERT race.

Sensitive data handling:
  device_id and ip_address are stripped from the payload before storage.
  They are never written to the database or emitted in log messages.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Optional, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.realtime_event import RealtimeEvent
from app.realtime.event_schema import (
    EventIngestResponse,
    EventSource,
    ProcessingStatus,
    TransactionEvent,
)

logger = logging.getLogger(__name__)


class EventService:
    """
    Stateless service — all methods are static; the DB session is passed in.
    """

    # ── Idempotency helpers ───────────────────────────────────────────────────

    @staticmethod
    def check_duplicate(db: Session, event_id: str) -> Optional[RealtimeEvent]:
        """Return an existing RealtimeEvent record for event_id, or None."""
        return (
            db.query(RealtimeEvent)
            .filter(RealtimeEvent.event_id == event_id)
            .first()
        )

    # ── Ingestion ─────────────────────────────────────────────────────────────

    @staticmethod
    def ingest(
        db: Session,
        event: TransactionEvent,
    ) -> Tuple[EventIngestResponse, bool]:
        """
        Persist a validated TransactionEvent idempotently.

        Parameters
        ----------
        db      : SQLAlchemy session (caller-managed transaction)
        event   : Fully validated TransactionEvent

        Returns
        -------
        (EventIngestResponse, is_new)
            is_new = True  → first time we have seen this event_id; event stored.
            is_new = False → duplicate; original record returned, no processing.
        """
        received_at = datetime.now(timezone.utc)

        # ── Guard 1: pre-insert duplicate check ──────────────────────────────
        existing = EventService.check_duplicate(db, event.event_id)
        if existing is not None:
            logger.info(
                f"[EventService] Duplicate rejected: event_id={event.event_id}"
            )
            return (
                EventIngestResponse(
                    event_id=existing.event_id,
                    transaction_id=existing.transaction_id,
                    is_duplicate=True,
                    processing_status=ProcessingStatus.DUPLICATE.value,
                    received_at=existing.received_at,
                    message="Duplicate event: already received and processed",
                ),
                False,
            )

        # ── Sanitise payload (strip device_id, ip_address before storage) ────
        payload_dict = event.payload.model_dump()
        payload_dict.pop("device_id", None)
        payload_dict.pop("ip_address", None)

        # ── Insert new record ─────────────────────────────────────────────────
        record = RealtimeEvent(
            event_id=event.event_id,
            transaction_id=event.transaction_id,
            source=event.source.value,
            is_synthetic=event.is_synthetic,
            scenario_name=event.scenario_name,
            event_timestamp=event.event_timestamp,
            received_at=received_at,
            payload_json=json.dumps(payload_dict),
            processing_status=ProcessingStatus.RECEIVED.value,
            is_duplicate=False,
            is_processed=False,
        )

        try:
            db.add(record)
            db.commit()
            db.refresh(record)
        except IntegrityError:
            # ── Guard 2: race-condition duplicate ─────────────────────────────
            db.rollback()
            logger.warning(
                f"[EventService] Race-condition duplicate for event_id={event.event_id}"
            )
            existing = EventService.check_duplicate(db, event.event_id)
            return (
                EventIngestResponse(
                    event_id=event.event_id,
                    transaction_id=event.transaction_id,
                    is_duplicate=True,
                    processing_status=ProcessingStatus.DUPLICATE.value,
                    received_at=existing.received_at if existing else received_at,
                    message="Duplicate event (concurrent insert): already received",
                ),
                False,
            )

        logger.info(
            f"[EventService] Ingested event_id={event.event_id} "
            f"txn={event.transaction_id} source={event.source.value} "
            f"amount={event.payload.amount:.2f}"
        )
        return (
            EventIngestResponse(
                event_id=record.event_id,
                transaction_id=record.transaction_id,
                is_duplicate=False,
                processing_status=ProcessingStatus.RECEIVED.value,
                received_at=record.received_at,
                message="Event received and queued for processing",
            ),
            True,
        )

    # ── Lifecycle updates ─────────────────────────────────────────────────────

    @staticmethod
    def mark_processed(
        db: Session,
        event_id: str,
        status: str = ProcessingStatus.SCORED.value,
    ) -> None:
        """Mark event as fully processed (called by Milestone 2 risk_stream)."""
        record = (
            db.query(RealtimeEvent)
            .filter(RealtimeEvent.event_id == event_id)
            .first()
        )
        if record:
            record.is_processed = True
            record.processing_status = status
            db.commit()

    @staticmethod
    def mark_failed(db: Session, event_id: str) -> None:
        """Mark event processing as failed."""
        record = (
            db.query(RealtimeEvent)
            .filter(RealtimeEvent.event_id == event_id)
            .first()
        )
        if record:
            record.processing_status = ProcessingStatus.FAILED.value
            db.commit()
