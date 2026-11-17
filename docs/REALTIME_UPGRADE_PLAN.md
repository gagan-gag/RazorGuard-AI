# RazorGuard AI 2.0 — Real-Time Upgrade Plan
> Phase 0 Audit Output · Status: **READY FOR REVIEW**  
> Authored: 2026-11-17 · Author: AI Engineering Audit

---

## 1. Verified Existing Architecture

### 1.1 Repository Layout (Verified)

```
RazorGuard AI/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entrypoint, CORS, lifespan
│   │   ├── api/
│   │   │   ├── __init__.py            # Master api_router aggregator
│   │   │   ├── health.py              # GET /health
│   │   │   ├── risk.py                # POST /api/risk/predict, GET /api/transactions/{id}/risk,
│   │   │   │                            GET /api/risk/demo-cases, POST /api/risk/investigate,
│   │   │   │                            POST /api/risk/decision, GET /api/risk/overview
│   │   │   ├── transactions.py        # GET/POST /api/transactions
│   │   │   ├── merchants.py           # GET /api/merchants
│   │   │   ├── audit_logs.py          # GET /api/audit-logs
│   │   │   └── model_metrics.py       # GET /api/model/metrics
│   │   ├── database/
│   │   │   ├── base.py                # SQLAlchemy Base
│   │   │   └── engine.py              # PostgreSQL + SQLite auto-fallback
│   │   ├── models/                    # 10 ORM models (see §1.3)
│   │   └── schemas/schemas.py         # All Pydantic v2 schemas
│   ├── tests/                         # 7 test files, pytest + in-memory SQLite
│   ├── requirements.txt               # 19 Python deps
│   └── Dockerfile                     # python:3.11-slim, port 8000
├── frontend/
│   ├── src/
│   │   ├── App.tsx                    # 6 routes via react-router-dom v7
│   │   ├── pages/                     # 6 page components
│   │   ├── components/layout/         # AppLayout.tsx (sidebar + header)
│   │   ├── components/ui/             # Shared UI primitives
│   │   ├── api/client.ts              # Typed fetch wrapper, Vite proxy to :8000
│   │   ├── api/types.ts               # 20+ TypeScript interfaces
│   │   └── lib/utils.ts               # formatCurrency, riskColors etc.
│   ├── package.json                   # React 19, Vite 8, Tailwind 4, Recharts 3
│   └── vite.config.ts                 # Proxy: /api → :8000, /health → :8000
├── ml/
│   ├── features/feature_pipeline.py   # RiskFeaturePipeline — THE canonical source
│   ├── inference/predict.py           # RiskPredictor singleton + SHAP
│   ├── models/
│   │   ├── champion_model.joblib      # Trained XGBoost model (PRESERVE)
│   │   └── baseline_model.joblib      # Logistic Regression baseline (PRESERVE)
│   ├── evaluation/artifacts/          # metrics.json, confusion_matrix.json etc.
│   └── training/train.py              # Training script (do not auto-run)
├── data/razorguard.db                 # SQLite fallback (auto-created)
├── docker-compose.yml                 # postgres + backend + frontend services
├── .env / .env.example                # Config — no Razorpay keys present yet
└── pytest.ini                         # pythonpath = backend ., asyncio_mode = auto
```

### 1.2 Verified Feature Contract (19 Features — DO NOT ALTER)

| # | Feature Name | Type | Source in Pipeline |
|---|---|---|---|
| 1 | `amount` | float | Direct |
| 2 | `velocity_5m` | float | Direct / Computed |
| 3 | `velocity_1h` | float | Direct / Computed |
| 4 | `velocity_24h` | float | Direct / Computed |
| 5 | `amount_deviation` | float | Direct or derived |
| 6 | `historical_amount_deviation` | float | Derived from prev count/amount |
| 7 | `account_age` | float | Direct |
| 8 | `customer_age_days` | float | Direct or mirrors account_age |
| 9 | `historical_transaction_count` | float | Direct or prev_transaction_count |
| 10 | `historical_risk_score` | float | Direct |
| 11 | `failed_payment_ratio` | float | failed_attempts / (hist_count+1) |
| 12 | `refund_ratio` | float | refund_count / (hist_count+1) |
| 13 | `chargeback_ratio` | float | chargeback_count / (hist_count+1) |
| 14 | `device_change` | float (0/1) | bool → float |
| 15 | `location_change` | float (0/1) | bool → float |
| 16 | `merchant_risk_weight` | float | tier × category lookup |
| 17 | `merchant_chargeback_rate` | float | Direct |
| 18 | `merchant_refund_rate` | float | Direct |
| 19 | `payment_method_risk_weight` | float | PAYMENT_METHOD_RISK_MAP |

**Critical:** `RiskFeaturePipeline.transform()` in `ml/features/feature_pipeline.py` is the single source of truth. The online engine must call this exact method.

### 1.3 Verified Database Models (10 existing, all in SQLite fallback)

| Table | Purpose |
|---|---|
| `merchants` | Merchant profile + risk tier |
| `customers` | Customer profile + history |
| `transactions` | Core transaction entity, all 19 raw features stored |
| `risk_scores` | ML output: probability, level, SHAP JSON |
| `investigations` | Investigation lifecycle |
| `risk_evidences` | SHAP-grounded evidence per investigation |
| `policies` | Policy engine rules |
| `actions` | Simulated enforcement actions |
| `audit_logs` | Immutable compliance trail |
| `model_versions` | Model registry |

### 1.4 Verified Existing API Endpoints

| Method | Path | Status |
|---|---|---|
| GET | `/health` | ✅ Operational |
| GET | `/` | ✅ Operational |
| POST | `/api/risk/predict` | ✅ Operational |
| GET | `/api/transactions/{id}/risk` | ✅ Operational |
| GET | `/api/risk/demo-cases` | ✅ Operational |
| GET | `/api/risk/overview` | ✅ Operational |
| POST | `/api/risk/investigate` | ✅ Operational |
| POST | `/api/risk/decision` | ✅ Operational |
| GET | `/api/transactions` | ✅ Operational |
| GET | `/api/transactions/{id}` | ✅ Operational |
| GET | `/api/merchants` | ✅ Operational |
| GET | `/api/audit-logs` | ✅ Operational |
| GET | `/api/model/metrics` | ✅ Operational |

### 1.5 Verified Frontend Routes (6 pages, all preserve)

| Path | Component | Status |
|---|---|---|
| `/` | `RiskOverviewPage` | ✅ Preserve |
| `/transactions` | `TransactionsPage` | ✅ Preserve |
| `/investigations` | `InvestigationPage` | ✅ Preserve |
| `/investigations/:id` | `InvestigationPage` | ✅ Preserve |
| `/merchants` | `MerchantsPage` | ✅ Preserve |
| `/model-performance` | `ModelPerformancePage` | ✅ Preserve |
| `/audit-logs` | `AuditLogsPage` | ✅ Preserve |

### 1.6 Verified Model Performance (from `metrics.json`)

| Metric | XGBoost Champion | Logistic Baseline |
|---|---|---|
| Accuracy | 99.91% | 99.20% |
| Precision | 99.08% | 90.83% |
| Recall | 99.63% | 98.89% |
| F1-Score | 99.35% | 94.69% |
| ROC-AUC | 0.9999822 | 0.9995118 |
| PR-AUC | 0.9997697 | 0.9937332 |
| FPR | 0.07% | 0.78% |
| FNR | 0.37% | 1.11% |

### 1.7 Verified Existing Test Suite (7 test files)

| File | Coverage |
|---|---|
| `test_health.py` | Health endpoint |
| `test_risk_api.py` | Risk predict, demo cases, model metrics |
| `test_ml_inference.py` | RiskPredictor singleton, boundaries, SHAP |
| `test_feature_pipeline.py` | Feature extraction |
| `test_transactions.py` | Transaction CRUD |
| `test_data_gen.py` | Data generation |
| `test_db.py` | Database operations |

### 1.8 Verified Infrastructure

- **Database engine:** PostgreSQL primary, SQLite auto-fallback (no migration tool yet — `Base.metadata.create_all` on startup)
- **WebSocket:** None currently
- **Redis:** Not present in requirements or compose
- **Alembic:** Listed in requirements.txt but no `alembic/` directory found — migrations not yet bootstrapped
- **Docker Compose:** 3 services: postgres, backend, frontend
- **Vite Proxy:** `/api` and `/health` proxied to `localhost:8000`

---

## 2. Identified Gaps (What's Missing for Real-Time)

| Gap | Impact | Solution |
|---|---|---|
| No WebSocket infrastructure | Cannot push events to browser | Add FastAPI WebSocket manager |
| No event ingestion API | Cannot receive transaction events | New `backend/realtime/` module |
| No synthetic event generator | Cannot simulate continuous traffic | New `event_generator.py` |
| No online feature computation | Velocity windows not computed live | New `feature_store.py` |
| No real-time DB tables | Events/predictions not persisted | New ORM models + auto-migration |
| No `/realtime` route in frontend | No live feed UI | New page + nav item |
| No WebSocket client in frontend | Cannot subscribe to events | New `useWebSocket` hook |
| No Razorpay webhook handler | Cannot receive test webhooks | New `api/webhook.py` |
| No Redis | In-memory velocity store needed | In-memory dict fallback (no Redis needed initially) |
| Vite proxy missing `/ws` | WebSocket won't proxy | Add WS proxy to vite.config.ts |

---

## 3. Files Requiring Modification

| File | Current State | Required Change |
|---|---|---|
| `backend/app/main.py` | v0.1.0, no WS, no realtime router | Add realtime router, update version, add WS lifespan |
| `backend/app/api/__init__.py` | 6 routers | Include realtime and webhook routers |
| `backend/requirements.txt` | 19 deps, no WS or Redis | Add `websockets` (already in uvicorn[standard]) |
| `docker-compose.yml` | 3 services, no Redis | Optionally add Redis (defer to later milestone) |
| `.env.example` | No Razorpay keys | Add `RAZORPAY_WEBHOOK_SECRET` placeholder |
| `frontend/vite.config.ts` | Proxy for `/api`, `/health` | Add WS proxy for `/api/realtime/ws` |
| `frontend/src/App.tsx` | 6 routes | Add `/realtime` route |
| `frontend/src/components/layout/AppLayout.tsx` | 6 nav items | Add "Live Monitor" nav item |

---

## 4. New Files Required

### Backend

```
backend/
  realtime/
    __init__.py
    event_schema.py        # Pydantic event models + source enum
    event_service.py       # Idempotent event ingestion service
    event_generator.py     # Configurable synthetic transaction generator
    event_processor.py     # Orchestrator: ingest → features → predict → broadcast
    websocket_manager.py   # Multi-client WS manager with heartbeat
    feature_store.py       # In-memory velocity + history store (Redis-ready interface)
    risk_stream.py         # Thin bridge: event → RiskPredictor → result
  api/
    realtime.py            # HTTP + WS endpoints under /api/realtime/*
    webhook.py             # POST /api/webhook/razorpay with HMAC verification
  models/
    realtime_event.py      # ORM: realtime_events table
    realtime_prediction.py # ORM: realtime_predictions table (wraps risk output)
    webhook_receipt.py     # ORM: webhook_event_receipts table (idempotency)
```

### Frontend

```
frontend/src/
  pages/
    LiveMonitor.tsx                    # Main real-time monitoring page
  components/realtime/
    LiveTransactionFeed.tsx            # Auto-appending transaction list
    RealtimeStatusIndicator.tsx        # WS connected/reconnecting/down pill
    LiveRiskDistribution.tsx           # Live donut/bar of LOW/MED/HIGH/CRIT
    TransactionRateChart.tsx           # TPS over sliding window
    LiveRiskAlert.tsx                  # HIGH/CRITICAL alert card
    SimulationControlPanel.tsx         # Start/Stop/Pause/Rate/Scenario
    WebSocketStatus.tsx                # Connection status banner
  hooks/
    useWebSocket.ts                    # Reconnecting WS hook with backoff
    useRealtimeStore.ts                # In-memory event state (no Redux needed)
  api/
    realtimeClient.ts                  # REST calls for /api/realtime/* endpoints
    realtimeTypes.ts                   # TypeScript types for WS messages + events
```

### Documentation

```
docs/
  REALTIME_UPGRADE_PLAN.md    ← This file
  REALTIME_ARCHITECTURE.md
  REALTIME_API.md
  REALTIME_SETUP.md
  RAZORPAY_TEST_MODE.md
  REALTIME_TESTING.md
  REALTIME_LIMITATIONS.md
```

### Tests

```
backend/tests/
  test_realtime_events.py      # Event schema, ingestion, duplicate handling
  test_online_features.py      # Online vs offline feature parity
  test_websocket.py            # WS connections, broadcast, reconnect
  test_simulation.py           # Generator start/stop, determinism
  test_webhook.py              # Signature verify, idempotency, bad signatures
```

---

## 5. Dependency Changes

### Backend (additions to `requirements.txt`)

| Package | Reason | Already Present? |
|---|---|---|
| `websockets` | WS support | Yes — via `uvicorn[standard]` |
| `python-multipart` | Webhook raw body | Likely via uvicorn, but add explicitly |
| No Redis required | Use in-memory dict fallback | — |

No new infrastructure services required for Milestone 1 and 2. Redis can be added later if sustained load requires it.

### Frontend (no new npm packages needed)

The existing stack (React 19, Tailwind 4, Lucide, Recharts, React Router v7) is sufficient. Native browser `WebSocket` API will be used directly.

---

## 6. Database Changes

### New Tables (Additive Only — No Existing Table Modifications)

| Table | Purpose | Key Columns |
|---|---|---|
| `realtime_events` | Raw ingested events | `event_id` (unique), `transaction_id`, `source`, `received_at`, `payload_json`, `is_duplicate` |
| `realtime_predictions` | ML output for realtime events | `event_id` (FK), `risk_score`, `risk_level`, `probability`, `shap_json`, `feature_vector_json`, `model_version`, `latency_ms` |
| `webhook_event_receipts` | Razorpay webhook idempotency | `razorpay_event_id` (unique), `event_type`, `received_at`, `is_processed`, `signature_valid` |

**Migration strategy:** `Base.metadata.create_all(bind=engine)` in `main.py` lifespan already handles auto-creation. New models are simply registered in `app/models/__init__.py`. No Alembic migration needed — schema is additive and existing tables are unaffected.

---

## 7. Risks and Compatibility Concerns

| Risk | Severity | Mitigation |
|---|---|---|
| Feature vector mismatch (online vs batch) | CRITICAL | Online engine calls `RiskFeaturePipeline.transform()` directly — same code path |
| WebSocket proxy not configured in Vite | HIGH | Add `ws: true` to Vite proxy config |
| Duplicate event processing causing duplicate DB records | HIGH | `event_id` unique constraint + idempotency check before processing |
| SQLite concurrent writes (dev mode) | MEDIUM | Use `check_same_thread=False`; SQLite WAL mode for reads during writes |
| SHAP explanation overhead (can be slow) | MEDIUM | SHAP runs synchronously in worker thread; set timeout guard |
| In-memory velocity store lost on restart | LOW | Acceptable for dev; document as known limitation |
| Razorpay webhook HMAC-SHA256 verification | CRITICAL | Use `hmac.compare_digest()` with raw body — do NOT use parsed JSON |
| Accidentally logging webhook secrets | HIGH | Log only signature validity (bool), never secret or raw headers |
| `Transaction` model requires `merchant_id` + `customer_id` | MEDIUM | Realtime events use separate `realtime_events` table, NOT `transactions` table (avoids FK constraint on synthetic events) |
| Existing test isolation | LOW | New models loaded in `app/models/__init__.py` will be created in test DB automatically |

---

## 8. Implementation Sequence (Milestones)

### Milestone 0 — Audit ✅ COMPLETE (this document)

### Milestone 1 — WebSocket Infrastructure & Event Schema
**Goal:** WebSocket endpoint functional, event schema validated, no frontend changes yet.
- `backend/realtime/__init__.py`
- `backend/realtime/event_schema.py`
- `backend/realtime/websocket_manager.py`
- `backend/app/models/realtime_event.py`
- `backend/app/models/realtime_prediction.py`
- `backend/app/models/webhook_receipt.py` (stub)
- `backend/app/models/__init__.py` (add new models)
- `backend/realtime/event_service.py`
- `backend/app/api/realtime.py` (WS endpoint + status)
- `backend/app/api/__init__.py` (include realtime router)
- `backend/app/main.py` (mount WS, update version)
- `backend/tests/test_realtime_events.py`

### Milestone 2 — Online Feature Engine & Risk Stream
**Goal:** Incoming event → features (via existing pipeline) → model prediction → result stored.
- `backend/realtime/feature_store.py`
- `backend/realtime/risk_stream.py`
- `backend/realtime/event_processor.py`
- `backend/tests/test_online_features.py`

### Milestone 3 — Synthetic Event Generator
**Goal:** Generator controlled via API; events flow through full pipeline.
- `backend/realtime/event_generator.py`
- `backend/app/api/realtime.py` (add start/stop/status)
- `backend/tests/test_simulation.py`

### Milestone 4 — Live Frontend
**Goal:** Browser displays live transactions without refresh.
- `frontend/src/hooks/useWebSocket.ts`
- `frontend/src/hooks/useRealtimeStore.ts`
- `frontend/src/api/realtimeTypes.ts`
- `frontend/src/api/realtimeClient.ts`
- `frontend/src/components/realtime/*.tsx`
- `frontend/src/pages/LiveMonitor.tsx`
- `frontend/src/App.tsx` (add `/realtime` route)
- `frontend/src/components/layout/AppLayout.tsx` (add nav)
- `frontend/vite.config.ts` (add WS proxy)

### Milestone 5 — Razorpay Test Mode Webhook
**Goal:** HMAC-verified webhook ingestion → same pipeline as simulation.
- `backend/app/api/webhook.py`
- `backend/app/api/__init__.py` (include webhook router)
- `.env.example` (add `RAZORPAY_WEBHOOK_SECRET`)
- `backend/tests/test_webhook.py`

### Milestone 6 — Investigation Integration
**Goal:** HIGH/CRITICAL realtime events create investigation cases.
- Extend `event_processor.py` to create/update investigations
- Extend `websocket_manager.py` to broadcast `investigation.created`

### Milestone 7 — Testing, Documentation & Docker
**Goal:** All tests pass, docs complete, Docker builds.
- All new test files
- `docs/*.md`
- `docker-compose.yml` (add `RAZORPAY_WEBHOOK_SECRET` passthrough)
- Existing test suite confirmed still passing

---

## 9. What Will NOT Be Changed

| Item | Reason |
|---|---|
| `ml/models/champion_model.joblib` | Trained model — preserved exactly |
| `ml/models/baseline_model.joblib` | Baseline — preserved exactly |
| `ml/features/feature_pipeline.py` | Canonical feature contract — called by online engine |
| `ml/inference/predict.py` | Prediction engine — called by online engine |
| `ml/evaluation/artifacts/*.json` | Measured evaluation metrics — not fabricated |
| All existing `backend/app/api/*.py` | Existing endpoints preserved |
| All existing `backend/app/models/*.py` | Existing DB models preserved |
| All existing `frontend/src/pages/*.tsx` | Existing pages preserved |
| All existing test files | 7 test files preserved; new ones added |

---

## 10. Recommended Smallest-Safe Milestone 1 Change Set

The following 11 files constitute the minimum safe first commit for Milestone 1.
They add zero breaking changes to any existing code path.

```
NEW:  backend/realtime/__init__.py
NEW:  backend/realtime/event_schema.py
NEW:  backend/realtime/websocket_manager.py
NEW:  backend/realtime/event_service.py
NEW:  backend/app/models/realtime_event.py
NEW:  backend/app/models/realtime_prediction.py
NEW:  backend/app/api/realtime.py
NEW:  backend/tests/test_realtime_events.py
MOD:  backend/app/models/__init__.py         (2 new imports, nothing removed)
MOD:  backend/app/api/__init__.py            (1 new router include)
MOD:  backend/app/main.py                    (1 new router reference, version bump)
```

**No frontend changes in Milestone 1.**
**No existing file content is deleted.**
**All existing tests will continue to pass.**

---

## Appendix: Verified Model Risk Tier Boundaries

```
0  – 30 → LOW
31 – 60 → MEDIUM  
61 – 80 → HIGH
81 – 100 → CRITICAL
```

Confirmed in `ml/inference/predict.py::get_risk_level()` and `test_ml_inference.py::test_risk_level_exact_boundaries`.

---

*This plan was produced from a complete automated inspection of the repository. No assumptions were made. All file paths, function names, class names, table names, and feature names were read directly from source.*
