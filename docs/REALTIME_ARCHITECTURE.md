# RazorGuard AI 2.0 — Real-Time Architecture & Systems Design

> **"Intelligent Risk. Explainable Decisions."**  
> Complete Real-Time Payment Risk Intelligence Architecture

---

## 1. High-Level System Architecture

```
                                 [ EVENT INGESTION ]
                                          │
            ┌─────────────────────────────┴─────────────────────────────┐
            ▼                                                           ▼
   [ Synthetic Event Stream ]                                 [ Razorpay Test Webhook ]
(Continuous Scenario Generator)                           (HMAC-SHA256 Signed Deliveries)
            │                                                           │
            └─────────────────────────────┬─────────────────────────────┘
                                          ▼
                               [ FASTAPI GATEWAY ]
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
         [ Two-Tier Idempotency ]                        [ Privacy Sanitization ]
    (Pre-insert Check + Race-Guard)                   (HMAC Telemetry / Strip Cleartext)
                  │                                               │
                  └───────────────────────┬───────────────────────┘
                                          ▼
                          [ ONLINE FEATURE ENGINE ]
               (Sliding Windows: 5m, 1h, 24h · Velocity · Deviation)
               (Exact Parity with Offline RiskFeaturePipeline Transform)
                                          │
                                          ▼
                          [ ML INFERENCE & EXPLAINABILITY ]
                       (Champion XGBoost Classifier · 19 Features)
                       (SHAP TreeExplainer Factor Attribution)
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
         [ DURABLE PERSISTENCE ]                         [ REAL-TIME PUBLISHER ]
    • realtime_events                               • WebSocket /api/realtime/ws
    • realtime_predictions                          • transaction.received
    • webhook_event_receipts                        • transaction.scored
    • audit_logs                                    • transaction.alert
                  │                                 • investigation.created
                  │                                               │
                  ▼                                               ▼
     [ HUMAN DECISION GATE ]                             [ LIVE MONITOR UI ]
(Deterministic Policy Chain Intercept)               (React 19 · Recharts · Lucide)
(Mandatory Review for Sensitive Actions)             (Real-time Streaming Without Refresh)
```

---

## 2. Core Architectural Pillars

### 2.1 Event Ingestion & Idempotency
- **Event Schemas**: Validated through Pydantic v2 (`TransactionEvent`, `TransactionEventPayload`, `WSMessage`).
- **Two-Tier Idempotency**:
  1. *Application Guard*: Query before write using `event_id`.
  2. *Database Guard*: Catch concurrent `IntegrityError` on unique constraint.
  - Guarantees zero duplicate processing and zero duplicate WebSocket broadcasting.

### 2.2 Online Feature Engine (`feature_store.py`)
- **19-Feature Mathematical Parity**: Every online feature vector is processed through `RiskFeaturePipeline.transform()`.
- **Anti-Leakage**: Transaction sliding windows strictly compute counts timestamped `[T - window, T)` without future event exposure.
- **Privacy-Preserving Telemetry**: Device IDs and geolocation strings are hashed via keyed HMAC-SHA256 (`TELEMETRY_HMAC_SALT`). Cleartext telemetry is never logged, stored in persistent tables, or broadcast.

### 2.3 ML Inference & Explainability (`risk_stream.py`)
- **Singleton Model Runner**: Loads serialized XGBoost champion model once into memory.
- **Deterministic Risk Tiers**:
  - `0 – 30`: **LOW** (Instant automated clearance)
  - `31 – 60`: **MEDIUM** (Step-up verification challenge simulated)
  - `61 – 80`: **HIGH** (Manual review required)
  - `81 – 100`: **CRITICAL** (Simulated hold, policy trigger, immediate escalation)
- **Local SHAP Explanations**: Generates mathematical point impacts for top contributing features without private chain-of-thought hallucination.

### 2.4 WebSocket Real-Time Infrastructure (`websocket_manager.py`)
- Multi-client connection registry guarded by `asyncio.Lock`.
- Non-blocking snapshotting prevents deadlocks during network broadcast.
- Periodic heartbeat every 30 seconds with automatic eviction of stale clients.
- Client reconnection support with exponential backoff on frontend.

### 2.5 Razorpay Test Mode Webhook Gateway (`webhook.py`)
- Cryptographic verification using `hmac.compare_digest()` and raw request bytes.
- Converts paise to INR currency values.
- Persists audit receipts in `webhook_event_receipts` table.
- Maps test mode events seamlessly into the online feature stream.
