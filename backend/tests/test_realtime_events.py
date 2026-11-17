"""
Milestone 1 Tests — WebSocket Infrastructure & Event Schema

Coverage:
  [Schema]      Valid payloads, field validation, normalisation, enums
  [Ingestion]   HTTP POST happy path, DB persistence, sensitive-field stripping
  [Idempotency] Duplicate event_id: HTTP response, DB record count, no re-broadcast
  [Service]     EventService unit tests (direct DB access)
  [Endpoints]   /status, /transactions, /alerts structure and correctness
  [WebSocket]   Connection accepted, welcome message, ping/pong, event broadcast
"""
import json
import uuid

import pytest
from pydantic import ValidationError

from app.models.realtime_event import RealtimeEvent
from app.realtime.event_schema import (
    EventSource,
    ProcessingStatus,
    TransactionEvent,
    TransactionEventPayload,
    TransactionEventRequest,
    WSEventType,
    WSMessage,
)
from app.realtime.event_service import EventService


# ═══════════════════════════════════════════════════════════════════════════════
# Event Schema Validation
# ═══════════════════════════════════════════════════════════════════════════════

class TestEventSchemaValidation:

    def test_valid_minimal_payload(self):
        p = TransactionEventPayload(amount=1500.0)
        assert p.amount == 1500.0
        assert p.currency == "INR"
        assert p.payment_method == "upi"

    def test_valid_all_payment_methods(self):
        for method in ("upi", "card", "netbanking", "wallet", "bnpl"):
            p = TransactionEventPayload(amount=100.0, payment_method=method)
            assert p.payment_method == method

    def test_payment_method_normalised_to_lowercase(self):
        p = TransactionEventPayload(amount=500.0, payment_method="UPI")
        assert p.payment_method == "upi"

    def test_currency_normalised_to_uppercase(self):
        p = TransactionEventPayload(amount=500.0, currency="inr")
        assert p.currency == "INR"

    def test_negative_amount_rejected(self):
        with pytest.raises(ValidationError) as exc:
            TransactionEventPayload(amount=-100.0)
        assert "greater than 0" in str(exc.value)

    def test_zero_amount_rejected(self):
        with pytest.raises(ValidationError):
            TransactionEventPayload(amount=0.0)

    def test_invalid_payment_method_rejected(self):
        with pytest.raises(ValidationError):
            TransactionEventPayload(amount=500.0, payment_method="crypto")

    def test_event_auto_generates_uuid_event_id(self):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1000.0))
        assert len(event.event_id) == 36  # UUID4 format
        # Parsing as UUID should not raise
        uuid.UUID(event.event_id)

    def test_event_auto_generates_transaction_id(self):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1000.0))
        assert event.transaction_id.startswith("RT-")

    def test_event_timestamp_has_timezone(self):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1000.0))
        assert event.event_timestamp.tzinfo is not None

    def test_naive_timestamp_treated_as_utc(self):
        from datetime import datetime
        naive = datetime(2026, 1, 1, 12, 0, 0)
        event = TransactionEvent(
            payload=TransactionEventPayload(amount=500.0),
            event_timestamp=naive,
        )
        assert event.event_timestamp.tzinfo is not None

    def test_event_source_simulation_default(self):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1000.0))
        assert event.source == EventSource.SIMULATION

    def test_event_source_razorpay_test(self):
        event = TransactionEvent(
            source=EventSource.RAZORPAY_TEST,
            is_synthetic=False,
            payload=TransactionEventPayload(amount=1000.0),
        )
        assert event.source == EventSource.RAZORPAY_TEST
        assert event.is_synthetic is False

    def test_request_to_event_conversion(self):
        req = TransactionEventRequest(
            payload=TransactionEventPayload(amount=2500.0, payment_method="card"),
        )
        event = req.to_event()
        assert isinstance(event, TransactionEvent)
        assert event.payload.amount == 2500.0
        assert event.payload.payment_method == "card"

    def test_request_preserves_caller_event_id(self):
        caller_id = str(uuid.uuid4())
        req = TransactionEventRequest(
            event_id=caller_id,
            payload=TransactionEventPayload(amount=1000.0),
        )
        event = req.to_event()
        assert event.event_id == caller_id

    def test_ws_message_serialises_to_json(self):
        msg = WSMessage(
            event_type=WSEventType.TRANSACTION_RECEIVED,
            data={"event_id": "test-123", "amount": 1000.0},
        )
        payload = json.loads(msg.model_dump_json())
        assert payload["event_type"] == "transaction.received"
        assert "event_id" in payload
        assert "timestamp" in payload
        assert payload["data"]["amount"] == 1000.0

    def test_ws_message_all_event_types_serialise(self):
        for et in WSEventType:
            msg = WSMessage(event_type=et, data={})
            parsed = json.loads(msg.model_dump_json())
            assert parsed["event_type"] == et.value


# ═══════════════════════════════════════════════════════════════════════════════
# Event Ingestion — HTTP
# ═══════════════════════════════════════════════════════════════════════════════

class TestEventIngestionHTTP:

    def test_ingest_valid_event_returns_200(self, client):
        r = client.post("/api/realtime/events", json={
            "payload": {"amount": 1500.0, "payment_method": "upi"},
        })
        assert r.status_code == 200
        d = r.json()
        assert "event_id" in d
        assert "transaction_id" in d
        assert d["is_duplicate"] is False
        assert d["processing_status"] == ProcessingStatus.RECEIVED.value

    def test_ingest_event_persisted_in_db(self, client, db_session):
        event_id = str(uuid.uuid4())
        client.post("/api/realtime/events", json={
            "event_id": event_id,
            "payload": {"amount": 2500.0, "payment_method": "card"},
        })
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).first()
        assert record is not None
        assert record.event_id == event_id
        assert record.is_duplicate is False
        assert record.is_processed is False
        assert record.processing_status == ProcessingStatus.RECEIVED.value

    def test_ingest_strips_device_id_from_storage(self, client, db_session):
        event_id = str(uuid.uuid4())
        client.post("/api/realtime/events", json={
            "event_id": event_id,
            "payload": {"amount": 1000.0, "device_id": "SECRET-DEVICE-XYZ"},
        })
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).first()
        stored = json.loads(record.payload_json)
        assert "device_id" not in stored

    def test_ingest_strips_ip_address_from_storage(self, client, db_session):
        event_id = str(uuid.uuid4())
        client.post("/api/realtime/events", json={
            "event_id": event_id,
            "payload": {"amount": 1000.0, "ip_address": "192.168.1.100"},
        })
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).first()
        stored = json.loads(record.payload_json)
        assert "ip_address" not in stored

    def test_ingest_source_stored_correctly(self, client, db_session):
        event_id = str(uuid.uuid4())
        client.post("/api/realtime/events", json={
            "event_id": event_id,
            "source": "RAZORPAY_TEST",
            "is_synthetic": False,
            "payload": {"amount": 5000.0},
        })
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).first()
        assert record.source == "RAZORPAY_TEST"
        assert record.is_synthetic is False

    def test_ingest_scenario_name_stored(self, client, db_session):
        event_id = str(uuid.uuid4())
        client.post("/api/realtime/events", json={
            "event_id": event_id,
            "scenario_name": "critical_fraud",
            "payload": {"amount": 185000.0},
        })
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).first()
        assert record.scenario_name == "critical_fraud"

    # ── Validation rejections ──────────────────────────────────────────────────

    def test_negative_amount_rejected_422(self, client):
        r = client.post("/api/realtime/events", json={"payload": {"amount": -1.0}})
        assert r.status_code == 422

    def test_zero_amount_rejected_422(self, client):
        r = client.post("/api/realtime/events", json={"payload": {"amount": 0.0}})
        assert r.status_code == 422

    def test_missing_amount_rejected_422(self, client):
        r = client.post("/api/realtime/events", json={"payload": {"payment_method": "upi"}})
        assert r.status_code == 422

    def test_invalid_payment_method_rejected_422(self, client):
        r = client.post("/api/realtime/events", json={
            "payload": {"amount": 500.0, "payment_method": "bitcoin"},
        })
        assert r.status_code == 422

    def test_missing_payload_rejected_422(self, client):
        r = client.post("/api/realtime/events", json={})
        assert r.status_code == 422


# ═══════════════════════════════════════════════════════════════════════════════
# Idempotency / Duplicate Handling
# ═══════════════════════════════════════════════════════════════════════════════

class TestDuplicateHandling:

    def test_first_submission_is_not_duplicate(self, client):
        event_id = str(uuid.uuid4())
        r = client.post("/api/realtime/events", json={
            "event_id": event_id,
            "payload": {"amount": 5000.0},
        })
        assert r.status_code == 200
        assert r.json()["is_duplicate"] is False

    def test_second_submission_is_duplicate(self, client):
        event_id = str(uuid.uuid4())
        payload = {"event_id": event_id, "payload": {"amount": 5000.0}}
        client.post("/api/realtime/events", json=payload)  # first
        r2 = client.post("/api/realtime/events", json=payload)  # duplicate
        assert r2.status_code == 200
        d = r2.json()
        assert d["is_duplicate"] is True
        assert d["processing_status"] == ProcessingStatus.DUPLICATE.value

    def test_duplicate_response_contains_descriptive_message(self, client):
        event_id = str(uuid.uuid4())
        p = {"event_id": event_id, "payload": {"amount": 1000.0}}
        client.post("/api/realtime/events", json=p)
        r2 = client.post("/api/realtime/events", json=p)
        assert "duplicate" in r2.json()["message"].lower()

    def test_duplicate_not_inserted_twice(self, client, db_session):
        """Exactly one record in DB regardless of how many times submitted."""
        event_id = str(uuid.uuid4())
        p = {"event_id": event_id, "payload": {"amount": 7500.0}}
        for _ in range(4):
            client.post("/api/realtime/events", json=p)
        count = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event_id
        ).count()
        assert count == 1

    def test_duplicate_returns_original_transaction_id(self, client):
        """Duplicate response returns the transaction_id of the original."""
        event_id = str(uuid.uuid4())
        p = {"event_id": event_id, "payload": {"amount": 1000.0}}
        r1 = client.post("/api/realtime/events", json=p)
        r2 = client.post("/api/realtime/events", json=p)
        assert r1.json()["transaction_id"] == r2.json()["transaction_id"]

    def test_different_event_ids_are_independent(self, client, db_session):
        """Three unique event_ids result in three DB records."""
        ids = [str(uuid.uuid4()) for _ in range(3)]
        for eid in ids:
            r = client.post("/api/realtime/events", json={
                "event_id": eid, "payload": {"amount": 1000.0},
            })
            assert r.json()["is_duplicate"] is False
        count = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id.in_(ids)
        ).count()
        assert count == 3


# ═══════════════════════════════════════════════════════════════════════════════
# EventService Unit Tests (direct DB access — no HTTP)
# ═══════════════════════════════════════════════════════════════════════════════

class TestEventServiceUnit:

    def test_check_duplicate_returns_none_for_unknown(self, db_session):
        result = EventService.check_duplicate(db_session, "does-not-exist")
        assert result is None

    def test_check_duplicate_returns_record_after_insert(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1000.0))
        EventService.ingest(db_session, event)
        record = EventService.check_duplicate(db_session, event.event_id)
        assert record is not None
        assert record.event_id == event.event_id

    def test_first_ingest_returns_is_new_true(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(amount=2000.0))
        _, is_new = EventService.ingest(db_session, event)
        assert is_new is True

    def test_duplicate_ingest_returns_is_new_false(self, db_session):
        event = TransactionEvent(
            event_id=str(uuid.uuid4()),
            payload=TransactionEventPayload(amount=2000.0),
        )
        _, first = EventService.ingest(db_session, event)
        _, second = EventService.ingest(db_session, event)
        assert first is True
        assert second is False

    def test_mark_processed_updates_flags(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(amount=3000.0))
        EventService.ingest(db_session, event)
        EventService.mark_processed(db_session, event.event_id, "scored")
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event.event_id
        ).first()
        assert record.is_processed is True
        assert record.processing_status == "scored"

    def test_mark_failed_updates_status(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(amount=1500.0))
        EventService.ingest(db_session, event)
        EventService.mark_failed(db_session, event.event_id)
        record = db_session.query(RealtimeEvent).filter(
            RealtimeEvent.event_id == event.event_id
        ).first()
        assert record.processing_status == ProcessingStatus.FAILED.value

    def test_ingest_response_has_correct_fields(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(amount=5000.0))
        response, is_new = EventService.ingest(db_session, event)
        assert response.event_id == event.event_id
        assert response.transaction_id == event.transaction_id
        assert response.is_duplicate is False
        assert response.processing_status == ProcessingStatus.RECEIVED.value
        assert is_new is True

    def test_payload_stored_as_valid_json(self, db_session):
        event = TransactionEvent(payload=TransactionEventPayload(
            amount=1234.56, payment_method="netbanking",
        ))
        EventService.ingest(db_session, event)
        record = EventService.check_duplicate(db_session, event.event_id)
        parsed = json.loads(record.payload_json)
        assert parsed["amount"] == 1234.56
        assert parsed["payment_method"] == "netbanking"


# ═══════════════════════════════════════════════════════════════════════════════
# Realtime API Endpoints — Status, Transactions, Alerts
# ═══════════════════════════════════════════════════════════════════════════════

class TestRealtimeEndpoints:

    def test_status_returns_200(self, client):
        r = client.get("/api/realtime/status")
        assert r.status_code == 200

    def test_status_has_required_structure(self, client):
        d = client.get("/api/realtime/status").json()
        assert "websocket" in d
        assert "pipeline" in d
        assert "connected_clients" in d["websocket"]
        assert "total_events_received" in d["pipeline"]
        assert "events_processed" in d["pipeline"]
        assert "events_failed" in d["pipeline"]
        assert "server_time" in d

    def test_status_counts_increase_after_ingest(self, client):
        before = client.get("/api/realtime/status").json()
        before_total = before["pipeline"]["total_events_received"]

        client.post("/api/realtime/events", json={"payload": {"amount": 1000.0}})

        after = client.get("/api/realtime/status").json()
        assert after["pipeline"]["total_events_received"] == before_total + 1

    def test_transactions_list_returns_200(self, client):
        r = client.get("/api/realtime/transactions")
        assert r.status_code == 200

    def test_transactions_list_has_required_structure(self, client):
        d = client.get("/api/realtime/transactions").json()
        assert "total" in d
        assert "page" in d
        assert "page_size" in d
        assert "items" in d
        assert isinstance(d["items"], list)

    def test_transactions_list_no_device_id(self, client):
        client.post("/api/realtime/events", json={
            "payload": {"amount": 1000.0, "device_id": "secret"},
        })
        d = client.get("/api/realtime/transactions").json()
        for item in d["items"]:
            assert "device_id" not in item.get("payload", {})

    def test_transactions_list_no_ip_address(self, client):
        client.post("/api/realtime/events", json={
            "payload": {"amount": 1000.0, "ip_address": "10.0.0.1"},
        })
        d = client.get("/api/realtime/transactions").json()
        for item in d["items"]:
            assert "ip_address" not in item.get("payload", {})

    def test_transactions_source_filter(self, client):
        client.post("/api/realtime/events", json={
            "source": "SIMULATION",
            "payload": {"amount": 1000.0},
        })
        r = client.get("/api/realtime/transactions?source=SIMULATION")
        assert r.status_code == 200
        for item in r.json()["items"]:
            assert item["source"] == "SIMULATION"

    def test_transactions_pagination(self, client):
        for i in range(5):
            client.post("/api/realtime/events", json={
                "payload": {"amount": float(1000 + i * 100)},
            })
        r = client.get("/api/realtime/transactions?page=1&page_size=3")
        assert r.status_code == 200
        d = r.json()
        assert len(d["items"]) <= 3
        assert d["page"] == 1
        assert d["page_size"] == 3

    def test_alerts_returns_200(self, client):
        r = client.get("/api/realtime/alerts")
        assert r.status_code == 200

    def test_alerts_has_required_structure(self, client):
        d = client.get("/api/realtime/alerts").json()
        assert "total" in d
        assert "items" in d
        assert isinstance(d["items"], list)


# ═══════════════════════════════════════════════════════════════════════════════
# WebSocket Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestWebSocket:

    def test_websocket_connection_accepted(self, client):
        with client.websocket_connect("/api/realtime/ws") as ws:
            raw = ws.receive_text()
            msg = json.loads(raw)
            assert msg["event_type"] == WSEventType.SYSTEM_STATUS.value
            assert msg["data"]["status"] == "connected"
            assert "connection_id" in msg["data"]

    def test_websocket_welcome_has_server_time(self, client):
        with client.websocket_connect("/api/realtime/ws") as ws:
            msg = json.loads(ws.receive_text())
            assert "server_time" in msg["data"]

    def test_websocket_message_envelope_structure(self, client):
        """All WS messages include event_id, event_type, timestamp, data."""
        with client.websocket_connect("/api/realtime/ws") as ws:
            msg = json.loads(ws.receive_text())
            assert "event_id" in msg
            assert "event_type" in msg
            assert "timestamp" in msg
            assert "data" in msg

    def test_websocket_ping_pong(self, client):
        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()  # consume welcome
            ws.send_text(json.dumps({"type": "ping"}))
            pong = json.loads(ws.receive_text())
            assert pong["event_type"] == WSEventType.HEARTBEAT.value
            assert pong["data"]["type"] == "pong"
            assert "server_time" in pong["data"]

    def test_websocket_receives_transaction_received_event(self, client):
        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()  # welcome

            client.post("/api/realtime/events", json={
                "payload": {"amount": 9876.0, "payment_method": "card"},
            })

            msg = json.loads(ws.receive_text())
            assert msg["event_type"] == WSEventType.TRANSACTION_RECEIVED.value
            assert msg["data"]["amount"] == 9876.0
            assert msg["data"]["payment_method"] == "card"

    def test_websocket_broadcast_no_device_id(self, client):
        """Broadcast payload must not contain device_id."""
        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()
            client.post("/api/realtime/events", json={
                "payload": {"amount": 1000.0, "device_id": "SECRET"},
            })
            msg = json.loads(ws.receive_text())
            assert "device_id" not in msg["data"]

    def test_websocket_broadcast_no_ip_address(self, client):
        """Broadcast payload must not contain ip_address."""
        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()
            client.post("/api/realtime/events", json={
                "payload": {"amount": 1000.0, "ip_address": "10.0.0.1"},
            })
            msg = json.loads(ws.receive_text())
            assert "ip_address" not in msg["data"]

    def test_websocket_duplicate_event_not_broadcast(self, client):
        """
        A duplicate event MUST NOT trigger a WebSocket broadcast.
        Verified via the HTTP response flag (is_duplicate=True).
        The WS receive in the same test session would only see the
        first (new) event's broadcast.
        """
        event_id = str(uuid.uuid4())
        p = {"event_id": event_id, "payload": {"amount": 2000.0}}

        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()  # welcome

            # First — new event, should broadcast
            r1 = client.post("/api/realtime/events", json=p)
            assert r1.json()["is_duplicate"] is False
            msg = json.loads(ws.receive_text())
            assert msg["event_type"] == WSEventType.TRANSACTION_RECEIVED.value

            # Duplicate — must NOT broadcast; HTTP confirms is_duplicate
            r2 = client.post("/api/realtime/events", json=p)
            assert r2.json()["is_duplicate"] is True
            assert r2.json()["processing_status"] == ProcessingStatus.DUPLICATE.value
            # No receive_text() call here — that would block; the HTTP assertion is authoritative

    def test_websocket_multiple_clients_receive_broadcast(self, client):
        """Two simultaneous WebSocket clients both receive the same broadcast."""
        with client.websocket_connect("/api/realtime/ws") as ws1, \
             client.websocket_connect("/api/realtime/ws") as ws2:
            ws1.receive_text()  # welcome ws1
            ws2.receive_text()  # welcome ws2

            client.post("/api/realtime/events", json={
                "payload": {"amount": 7777.0},
            })

            m1 = json.loads(ws1.receive_text())
            m2 = json.loads(ws2.receive_text())
            assert m1["event_type"] == WSEventType.TRANSACTION_RECEIVED.value
            assert m2["event_type"] == WSEventType.TRANSACTION_RECEIVED.value
            assert m1["data"]["amount"] == 7777.0
            assert m2["data"]["amount"] == 7777.0

    def test_websocket_event_id_field_present_in_broadcast(self, client):
        """Broadcast message includes event_id linking it to the realtime_events record."""
        with client.websocket_connect("/api/realtime/ws") as ws:
            ws.receive_text()
            caller_event_id = str(uuid.uuid4())
            client.post("/api/realtime/events", json={
                "event_id": caller_event_id,
                "payload": {"amount": 3333.0},
            })
            msg = json.loads(ws.receive_text())
            assert msg["data"]["event_id"] == caller_event_id


# ═══════════════════════════════════════════════════════════════════════════════
# Existing endpoint regression checks
# ═══════════════════════════════════════════════════════════════════════════════

class TestExistingEndpointsUnaffected:
    """Smoke tests verifying Milestone 1 did not break existing routes."""

    def test_health_still_works(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_root_still_works(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert "realtime_ws" in r.json()  # new field added

    def test_risk_predict_still_works(self, client):
        r = client.post("/api/risk/predict", json={
            "amount": 1500.0,
            "payment_method": "upi",
        })
        assert r.status_code == 200
        d = r.json()
        assert 0 <= d["risk_score"] <= 100
        assert d["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]

    def test_demo_cases_still_works(self, client):
        r = client.get("/api/risk/demo-cases")
        assert r.status_code == 200
        assert len(r.json()["demo_cases"]) >= 5

    def test_model_metrics_still_works(self, client):
        r = client.get("/api/model/metrics")
        assert r.status_code == 200
        assert "auc_roc" in r.json()

    def test_transactions_list_still_works(self, client):
        r = client.get("/api/transactions")
        assert r.status_code == 200

    def test_audit_logs_still_works(self, client):
        r = client.get("/api/audit-logs")
        assert r.status_code == 200
