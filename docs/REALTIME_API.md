# RazorGuard AI 2.0 — Real-Time API & WebSocket Reference

> **"Intelligent Risk. Explainable Decisions."**  
> Complete technical reference for REST and WebSocket interfaces.

---

## 1. REST API Endpoints

### 1.1 Ingest Transaction Event
**`POST /api/realtime/events`**

Ingests a single transaction event into the online risk engine. Evaluates the 19 canonical features, runs the XGBoost champion model, persists the outcome, and broadcasts real-time updates over WebSocket.

**Request Body (`application/json`):**
```json
{
  "event_id": "evt_sample_001",
  "event_source": "simulation",
  "timestamp": "2026-11-17T12:00:00Z",
  "transaction_id": "txn_sample_001",
  "customer_id": "cust_demo_8821",
  "merchant_id": "merch_demo_019",
  "amount": 85000.00,
  "currency": "INR",
  "payment_method": "upi",
  "device_id": "dev_mac_4829104",
  "ip_address": "103.211.108.143",
  "location": "Mumbai, India",
  "customer_account_age_days": 450,
  "merchant_category": "e-commerce",
  "merchant_risk_tier": "standard",
  "merchant_chargeback_rate": 0.015,
  "merchant_refund_rate": 0.035,
  "historical_txn_count": 62,
  "refund_count": 0,
  "chargeback_count": 0,
  "failed_attempts": 0
}
```

**Field Specifications:**
- `event_id` (string, optional): Unique UUID or caller reference. If omitted, server generates a UUID.
- `event_source` (string, optional): `"simulation"`, `"razorpay_test"`, or `"api"`. Defaults to `"simulation"`.
- `amount` (float, required): Transaction amount in currency units (strictly positive `> 0`).
- `currency` (string, optional): ISO code (e.g. `"INR"`).
- `payment_method` (string, required): `"card"`, `"upi"`, `"netbanking"`, `"wallet"`.
- Telemetry fields (`device_id`, `ip_address`, `location`): Sanitized into keyed HMAC-SHA256 digests before storage.

**Success Response (`200 OK`):**
```json
{
  "status": "success",
  "event_id": "evt_sample_001",
  "transaction_id": "txn_sample_001",
  "risk_score": 14.2,
  "risk_level": "LOW",
  "action_recommended": "APPROVE",
  "processing_latency_ms": 28.4,
  "is_duplicate": false
}
```

**Duplicate Event Response (`200 OK` - Idempotent):**
```json
{
  "status": "ignored",
  "event_id": "evt_sample_001",
  "is_duplicate": true,
  "message": "Event already processed"
}
```

---

### 1.2 System Health & Real-Time Status
**`GET /api/realtime/status`**

Returns real-time engine telemetry, connected WebSocket client counts, sliding window sizes, simulation worker state, and measured latency percentiles.

**Response (`200 OK`):**
```json
{
  "status": "healthy",
  "active_ws_connections": 3,
  "simulation_active": true,
  "simulation_scenario": "mixed",
  "simulation_tps": 5.0,
  "total_events_processed": 1420,
  "recent_throughput_tps": 5.2,
  "avg_processing_latency_ms": 28.7,
  "latency_p50_ms": 26.5,
  "latency_p95_ms": 31.8,
  "latency_p99_ms": 78.4,
  "active_customers_in_window": 112,
  "model_loaded": true,
  "model_version": "xgboost_v1"
}
```

---

### 1.3 Paginated Real-Time Transactions
**`GET /api/realtime/transactions?limit=50&offset=0`**

Retrieves recently scored transactions from the persistent `realtime_events` and `realtime_predictions` tables.

**Response (`200 OK`):**
```json
{
  "total": 1420,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "event_id": "evt_abc123",
      "transaction_id": "txn_00491",
      "timestamp": "2026-11-17T12:05:32Z",
      "customer_id": "cust_109",
      "merchant_id": "merch_02",
      "amount": 185000.0,
      "currency": "INR",
      "payment_method": "card",
      "risk_score": 98.4,
      "risk_level": "CRITICAL",
      "action_recommended": "SIMULATED_HOLD",
      "top_factors": [
        {"feature": "amount_deviation", "impact": "+42.1"},
        {"feature": "velocity_5m", "impact": "+24.8"}
      ],
      "investigation_id": "inv_realtime_489"
    }
  ]
}
```

---

### 1.4 Real-Time Suspicious Alerts
**`GET /api/realtime/alerts?limit=20`**

Retrieves recent alerts categorized as `HIGH` (score 61–80) or `CRITICAL` (score 81–100).

---

### 1.5 Dynamic Case & Investigation Resolver
**`GET /api/risk/case/{case_id}`**

Dynamically retrieves the full transaction context and 19-feature payload for any investigation case.
Searches in priority order:
1. Curated demo cases (`demo_critical`, `demo_high`, `demo_medium`, `demo_low`, `demo_legit_high_value`).
2. Live real-time stream transactions (`realtime_events` & `realtime_predictions` by `transaction_id` or `event_id`).
3. Historical database transactions (`transactions` table by `id` or `transaction_ref`).

**Response (`200 OK`):**
```json
{
  "id": "SIM-622A38ED29",
  "name": "SIM-622A38ED29 (Real-Time velocity_burst)",
  "description": "Live stream transaction (CARD) — velocity_burst",
  "transaction_ref": "SIM-622A38ED29",
  "payload": {
    "amount": 29084.0,
    "currency": "INR",
    "payment_method": "card",
    "merchant_category": "digital_goods",
    "merchant_risk_tier": "high",
    "velocity_5m": 12,
    "amount_deviation": 4.86,
    "device_change": true,
    "location_change": true,
    "country": "IN",
    "city": "Mumbai"
  },
  "is_demo": false,
  "source": "SIMULATION",
  "scenario_name": "velocity_burst",
  "pred_risk_score": 100,
  "pred_risk_level": "CRITICAL"
}
```

**`GET /api/risk/investigate/{case_id}`**

Directly runs and returns the full AI investigation response (`AIInvestigationResponse`) for any case ID (synthesizes evidence, computes SHAP feature attributions, and checks deterministic policy chains).

---

### 1.6 Simulation Controls
Allows dynamic, runtime control of the synthetic event stream generator without server restarts.

- **`POST /api/realtime/simulation/start`**
  ```json
  {
    "scenario": "mixed",
    "target_tps": 5.0,
    "seed": 42
  }
  ```
  *Supported Scenarios:* `"normal"`, `"suspicious_high_value"`, `"velocity_burst"`, `"auth_failure_storm"`, `"location_hop"`, `"legit_high_value"`, `"mixed"`.

- **`POST /api/realtime/simulation/stop`**: Terminates the background generation task cleanly.
- **`POST /api/realtime/simulation/pause`**: Temporarily halts event generation while preserving state.
- **`POST /api/realtime/simulation/resume`**: Resumes paused generation.
- **`POST /api/realtime/simulation/configure`**: Adjusts TPS rate or active scenario on the fly.

---

### 1.6 Razorpay Test Mode Webhook Gateway
**`POST /api/webhook/razorpay`**

Receives live webhook payloads from Razorpay Test Mode.

**Required Request Headers:**
- `X-Razorpay-Signature`: Cryptographic HMAC-SHA256 signature calculated from the raw HTTP payload using `RAZORPAY_WEBHOOK_SECRET`.
- `Content-Type`: `application/json`

**Sample Event Payload:**
```json
{
  "entity": "event",
  "account_id": "acc_test_demo",
  "event": "payment.authorized",
  "contains": ["payment"],
  "payload": {
    "payment": {
      "entity": {
        "id": "pay_TEST12345678",
        "amount": 1250000,
        "currency": "INR",
        "status": "authorized",
        "order_id": "order_TEST987654",
        "method": "upi",
        "vpa": "customer@okhdfcbank",
        "email": "customer@example.com",
        "contact": "+919876543210",
        "fee": 2500,
        "tax": 450,
        "error_code": null,
        "created_at": 1795000000
      }
    }
  },
  "created_at": 1795000000
}
```

**Security & Behavior:**
- Converts amount from paise (1,250,000 paise) to INR (₹12,500.00).
- Verifies signature using constant-time `hmac.compare_digest()`.
- Idempotently logs deliveries in `webhook_event_receipts`.
- Feeds transaction directly into the real-time scoring stream.

---

## 2. WebSocket Protocol (`/api/realtime/ws`)

### 2.1 Connection Lifecycle
- **Endpoint**: `ws://<host>:<port>/api/realtime/ws`
- **Authentication**: Bearer token or session handshake supported; open in development.
- **Heartbeat**: Ping/pong frame transmitted every 30 seconds. Inactive sockets closed gracefully.

### 2.2 Standard Message Envelope
Every message sent by the server adheres to the uniform `WSMessage` schema:
```json
{
  "event_id": "evt_38f9024a-10b2-4d2a-8ce8-71bf482e983a",
  "event_type": "transaction.scored",
  "timestamp": "2026-11-17T12:10:45.123456Z",
  "data": { ... }
}
```

### 2.3 Event Types & Payload Schemas

#### 1. `transaction.received`
Broadcast immediately upon event validation and two-tier idempotency check.
```json
{
  "event_id": "evt_...",
  "event_type": "transaction.received",
  "timestamp": "2026-11-17T12:10:45.100Z",
  "data": {
    "transaction_id": "txn_00491",
    "customer_id": "cust_109",
    "merchant_id": "merch_02",
    "amount": 85000.0,
    "currency": "INR",
    "payment_method": "card",
    "event_source": "simulation"
  }
}
```

#### 2. `transaction.scored`
Broadcast once online features are derived and XGBoost champion inference completes.
```json
{
  "event_id": "evt_...",
  "event_type": "transaction.scored",
  "timestamp": "2026-11-17T12:10:45.128Z",
  "data": {
    "transaction_id": "txn_00491",
    "risk_score": 98.4,
    "risk_level": "CRITICAL",
    "action_recommended": "SIMULATED_HOLD",
    "latency_ms": 28.0,
    "top_factors": [
      {
        "feature": "amount_deviation",
        "description": "Transaction amount 11.2x above customer rolling average",
        "impact": "+42.1"
      },
      {
        "feature": "velocity_5m",
        "description": "5 transactions observed within the past 5 minutes",
        "impact": "+24.8"
      }
    ]
  }
}
```

#### 3. `transaction.alert`
Broadcast specifically for high-risk transactions (`HIGH` or `CRITICAL`).
```json
{
  "event_id": "evt_...",
  "event_type": "transaction.alert",
  "timestamp": "2026-11-17T12:10:45.130Z",
  "data": {
    "transaction_id": "txn_00491",
    "risk_level": "CRITICAL",
    "risk_score": 98.4,
    "reason": "Extreme amount anomaly combined with rapid velocity burst",
    "action": "SIMULATED_HOLD",
    "investigation_id": "inv_realtime_489"
  }
}
```

#### 4. `investigation.created`
Broadcast when high-risk transactions trigger a human investigation record.
```json
{
  "event_id": "evt_...",
  "event_type": "investigation.created",
  "timestamp": "2026-11-17T12:10:45.132Z",
  "data": {
    "investigation_id": "inv_realtime_489",
    "transaction_id": "txn_00491",
    "assigned_priority": "P0_CRITICAL",
    "status": "OPEN",
    "policy_rule_triggered": "RULE_CRITICAL_AMOUNT_VELOCITY"
  }
}
```
