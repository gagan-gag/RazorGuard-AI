# 🛡️ RazorGuard AI 2.0 — Real-Time Payment Risk Intelligence Platform

> **"Intelligent Risk. Explainable Decisions. Human Governance."**  
> *Production-Grade Real-Time Payment Risk Intelligence, Sub-30ms XGBoost Inference, SHAP Attribution, WebSocket Streaming & Human-in-the-Loop Policy Governance*

Built for the **Razorpay AI Buildathon — AI Risk Manager Track**.

---

## 🚀 What's New in RazorGuard AI 2.0 (Real-Time Upgrade)

RazorGuard AI has evolved from an offline batch-scoring system into a high-throughput, **sub-30ms real-time payment risk intelligence platform**:

* **Dual Real-Time Event Ingestion**:
  1. **Continuous Synthetic Simulation Stream**: Configurable multi-scenario generator (0.1–20 TPS) simulating velocity bursts, location hopping, and high-value anomalies.
  2. **Razorpay Test Mode Webhook Gateway (`/api/webhook/razorpay`)**: Cryptographic HMAC-SHA256 signature verification, paise-to-INR normalization, and zero-duplicate delivery tracking.
* **Online Feature Engine (`OnlineFeatureStore`)**:
  - Sub-8ms sliding window velocities ($5\text{m}$, $1\text{h}$, $24\text{h}$) and customer amount deviations.
  - Mathematical parity with offline `RiskFeaturePipeline.transform()`.
  - Privacy-preserving keyed HMAC-SHA256 telemetry hashing (`TELEMETRY_HMAC_SALT`).
* **Sub-30ms ML Risk Inference & SHAP Explainability**:
  - Serialized XGBoost champion model evaluating the canonical 19-feature vector.
  - Point-in-time SHAP factor attributions explaining every risk score.
  - Strict boundary calibration: `0–30` (LOW), `31–60` (MEDIUM), `61–80` (HIGH), `81–100` (CRITICAL).
* **Enterprise Multi-Client WebSocket Infrastructure (`/api/realtime/ws`)**:
  - Async-locked connection registry, 30-second heartbeats, non-blocking broadcast snapshotting.
  - Automatic reconnection with exponential backoff on frontend.
* **Live React 19 Monitoring Dashboard (`/realtime` - `LiveMonitor.tsx`)**:
  - Streaming transaction feed without page refresh.
  - Real-time KPIs, Recharts risk distribution, and interactive simulation controls.
  - Instant high-risk alert drawer with 1-click routing to human investigation workflows.
* **Dynamic Case Investigation Engine (`/investigations?case={id}`)**:
  - Seamless 1-click investigation linking from any live transaction in the stream or alert drawer.
  - Automatically queries the case context from `realtime_events` / `realtime_predictions` or database transactions.
  - Runs the full 7-step risk intelligence lifecycle on the exact transaction telemetry: evaluates the XGBoost champion model, computes specific SHAP feature attributions, extracts grounded evidence items, checks deterministic policy rules, and routes to the human decision gate.
* **Two-Tier Idempotency & Defensive Security**:
  - Application pre-insert check + database `IntegrityError` race catch guarantees zero duplicate processing or broadcasts.
  - Mandatory human approval gate for sensitive simulated enforcement.

---

## 📚 Real-Time Documentation Index
- [Architecture & System Design](file:///d:/PROJECTS/RazorGuard%20AI/docs/REALTIME_ARCHITECTURE.md)
- [REST & WebSocket API Reference](file:///d:/PROJECTS/RazorGuard%20AI/docs/REALTIME_API.md)
- [Setup & Local Execution Guide](file:///d:/PROJECTS/RazorGuard%20AI/docs/REALTIME_SETUP.md)
- [Razorpay Test Mode Integration Manual](file:///d:/PROJECTS/RazorGuard%20AI/docs/RAZORPAY_TEST_MODE.md)
- [Testing & Parity Verification Report](file:///d:/PROJECTS/RazorGuard%20AI/docs/REALTIME_TESTING.md)
- [Architectural Boundaries & Limitations](file:///d:/PROJECTS/RazorGuard%20AI/docs/REALTIME_LIMITATIONS.md)

---

## 📌 Executive Summary

### The Problem
Modern payment gateways process millions of transactions per day across diverse merchant ecosystems. Payment risk teams face four critical challenges:
1. **Opaque ML Black Boxes**: Traditional scoring models provide probabilities without human-interpretable rationale, forcing manual guesswork.
2. **False-Positive Friction**: Naive rules block legitimate high-value spenders, damaging customer lifetime value and merchant revenue.
3. **Investigation Bottlenecks**: Risk analysts spend 70%+ of their time assembling cross-table telemetry rather than making strategic decisions.
4. **Compliance & Audit Gaps**: Decisions and administrative freezes lack immutable, structured audit trails aligned with SOC-2 and ISO 27001 standards.

### The RazorGuard AI Solution
RazorGuard AI bridges high-throughput machine learning classification with real-time SHAP explainability, grounded AI risk investigation, deterministic policy enforcement, and a mandatory human approval gate:
* **Real-Time ML Risk Detection**: 19-feature leakage-safe anomaly scoring engine with deterministic 0–100 risk scoring.
* **Granular SHAP Explainability**: TreeExplainer exact attribution points showing *why* each transaction received its specific risk score.
* **Grounded AI Risk Investigator**: Synthesizes verified telemetry into operational incident narratives with zero hallucination.
* **Deterministic Policy Engine**: Evaluates transparent, deterministic rule chains (e.g., *Critical Risk Anomaly Policy v1.0*).
* **Human-in-the-Loop Governance**: Mandatory 4-eyes approval gate before any simulated administrative hold or decline is enacted.
* **False-Positive Cost Optimization**: Squeezes false-positive friction costs by **98.4%** (saving **₹450,797.34** on evaluation test set).
* **Compliance-Oriented Audit Trail**: Immutable SOC-2 / ISO 27001–aligned event timeline tracking every lifecycle event from ingest to resolution.

---

## 🏛️ System Architecture

![RazorGuard AI Enterprise Architecture](docs/architecture.png)

```mermaid
flowchart LR
    A[Incoming Transaction Telemetry] --> B[19-Feature Risk Pipeline]
    B --> C[XGBoost Champion Risk Engine]
    C --> D[0–100 Calibrated Risk Score]
    D --> E[SHAP TreeExplainer Attributions]
    E --> F[AI Risk Investigator Grounded Reasoning]
    F --> G[Deterministic Policy Engine]
    G --> H{Requires Review?}
    H -- Auto-Clear --> I[Simulated Instant Authorization]
    H -- Yes --> J[Simulated Hold & Step-Up]
    J --> K[Human Analyst Decision Gate]
    K --> L[Simulated Action Execution]
    L --> M[Compliance Audit Trail SOC-2 Aligned]
```

### The 5-Layer Decision Lifecycle

| Layer | Component | Core Question Answered | Operational Output |
| :--- | :--- | :--- | :--- |
| **Layer 1** | **ML Risk Engine** | *"What is the probability this transaction is suspicious?"* | 0–100 Risk Score & Calibrated Risk Level (LOW/MED/HIGH/CRITICAL) |
| **Layer 2** | **SHAP Explainability** | *"Why did the model assign this risk?"* | Exact mathematical feature attribution points (+/- impact points) |
| **Layer 3** | **AI Risk Investigator** | *"What does the available evidence mean operationally?"* | Grounded incident assessment, telemetry signals & exposure estimate |
| **Layer 4** | **Policy Engine** | *"What action should the organization take under its rules?"* | Deterministic rule matching (*Critical Risk Anomaly Policy v1.0*) |
| **Layer 5** | **Human Analyst Gate** | *"Approve or reject the proposed simulated action."* | Human decision (Approve/Reject/Escalate/False-Positive) & audit log |

---

## 📊 Canonical Model Evaluation & Metrics

The model is evaluated using a strictly **chronological 70/15/15 temporal split** on 50,000 transactions to prevent data leakage.

*Source of Truth: `ml/evaluation/artifacts/metrics.json`*

### Evaluation Metrics (Held-Out Test Set, N = 7,500 transactions)

| Metric | Baseline (Logistic Regression) | Champion Model (XGBoost) | Lift / Improvement |
| :--- | :--- | :--- | :--- |
| **ROC-AUC** | 0.99951 | **0.99998** | +0.0005 |
| **PR-AUC** | 0.99373 | **0.99977** | +0.0060 |
| **Precision** | 0.9083 (90.83%) | **0.9908 (99.08%)** | **+8.25%** |
| **Recall** | 0.9889 (98.89%) | **0.9963 (99.63%)** | +0.74% |
| **F1-Score** | 0.9469 | **0.9935** | **+0.0466** |
| **Accuracy** | 0.9920 (99.20%) | **0.9991 (99.91%)** | +0.71% |
| **False Positive Rate (FPR)** | 0.00776 (0.78%) | **0.00072 (0.07%)** | **-90.7% False Alarm Drop** |
| **False Negative Rate (FNR)** | 0.01109 (1.11%) | **0.00370 (0.37%)** | -66.6% Missed Rate |

### Confusion Matrix (Held-out Test Set, N = 7,500)
* **True Negatives (TN)**: 6,954 *(Legitimate payments cleared seamlessly)*
* **False Positives (FP)**: 5 *(Legitimate payments flagged for review — down from 54)*
* **False Negatives (FN)**: 2 *(Missed attacks — down from 6)*
* **True Positives (TP)**: 539 *(Attacks accurately intercepted)*
* **Total Samples**: 6,954 + 5 + 2 + 539 = **7,500**

---

## 💰 False-Positive Cost & Financial Impact Analysis

In high-volume payment processing, false positives cause direct merchant revenue loss and customer abandonment. RazorGuard AI tracks exact financial impact metrics defined strictly as $\sum \text{amount for legitimate transactions incorrectly flagged}$:

| Financial Metric | Baseline Model | Primary Champion (XGBoost) | Financial Benefit |
| :--- | :--- | :--- | :--- |
| **False Positives Count** | 54 txns | **5 txns** | 90.7% friction reduction |
| **Total False Positive Cost** | INR 458,244.73 | **INR 7,447.39** | **INR 450,797.34 saved (98.4% reduction)** |
| **Avg False Positive Basket** | INR 8,486.01 | **INR 1,489.48** | -82.4% typical held size |
| **Max False Positive Basket** | INR 49,704.34 | **INR 2,774.50** | -94.4% peak held value |
| **False Negative Exposure** | INR 98,941.21 | **INR 21,888.93** | 77.9% reduction in undetected fraud |
| **Fraud Value Intercepted (TP)** | INR 33,774,427.05 | **INR 33,851,479.33** | Comprehensive risk quarantine |

---

## 🎯 Deterministic Risk Tiers & Showcase Cases

RazorGuard AI enforces deterministic tier boundaries with calibrated confidence:

| Risk Score | Tier | Action & Review Protocol | Typical Scenario |
| :--- | :--- | :--- | :--- |
| **`0 – 30`** | **LOW** | Instant Simulated Clearance | Clean historical behavior on recognized device |
| **`31 – 60`** | **MEDIUM** | Step-Up Verification / Frictionless OTP | First-time category purchase or moderate delta |
| **`61 – 80`** | **HIGH** | Simulated Review / High Priority Queue | Significant basket surge with auth retries |
| **`81 – 100`** | **CRITICAL** | **Simulated Hold / Mandatory Human Review** | Account takeover, international geo-hop, burst velocity |

### Curated Interactive Demo Cases

1. **`RP-DEMO-CRITICAL` (Primary Showcase)**:
   * **Amount**: ₹185,000 | **Risk Score**: 100 / 100 | **Tier**: CRITICAL | **p**: 0.9999
   * **Telemetry**: Foreign IP jump (Moscow, RU), 6 failed auth retries, 14.5x amount surge, new device fingerprint, high velocity burst (12 in 5m).
   * **Policy Triggered**: *Critical Risk Anomaly Policy v1.0*
   * **Action**: Simulated Hold & Mandatory 4-Eyes Human Analyst Review.
2. **`RP-DEMO-LEGIT-HIGH-VALUE` (False-Positive Story)**:
   * **Amount**: ₹85,000 | **Risk Score**: 2 / 100 | **Tier**: LOW | **p**: 0.0150
   * **Telemetry**: Established 800-day verified account, 60 historical clean purchases, zero disputes, recognized device, domestic network routing.
   * **Key Lesson**: *High transaction amount alone does not imply fraud.* Counterbalancing behavioral context prevents false-positive friction.
3. **`RP-DEMO-HIGH`**:
   * **Amount**: ₹1,535.52 | **Risk Score**: 76 / 100 | **Tier**: HIGH | Elevated deviation (+3.48x) with 2 auth retries.
4. **`RP-DEMO-MEDIUM`**:
   * **Amount**: ₹1,313.08 | **Risk Score**: 46 / 100 | **Tier**: MEDIUM | Single location discrepancy with established profile.
5. **`RP-DEMO-LOW`**:
   * **Amount**: ₹1,250.00 | **Risk Score**: 4 / 100 | **Tier**: LOW | Routine domestic purchase on recognized device.

---

## 🔍 Feature Engineering Pipeline (19 Leakage-Safe Features)

All 19 features are engineered using strict backward-looking historical baselines to prevent data leakage:
1. `amount` — Current transaction value
2. `velocity_5m` — Number of transactions attempted in the trailing 5-minute window
3. `velocity_1h` — Transactions in trailing 1-hour window
4. `velocity_24h` — Transactions in trailing 24-hour window
5. `amount_deviation` — Ratio of current amount vs customer historical mean
6. `historical_amount_deviation` — Variance relative to account lifetime average
7. `account_age` — Account lifetime in days
8. `customer_age_days` — Verified customer age
9. `historical_transaction_count` — Cumulative lifetime transaction count
10. `historical_risk_score` — Rolling mean historical risk index
11. `failed_payment_ratio` — Ratio of failed authorization retries
12. `refund_ratio` — Historical refund frequency
13. `chargeback_ratio` — Lifetime dispute / chargeback ratio
14. `device_change` — Boolean flag indicating unrecognized hardware fingerprint
15. `location_change` — Boolean flag indicating rapid geographic hop
16. `merchant_risk_weight` — Category-specific risk tier weight
17. `merchant_chargeback_rate` — Aggregate merchant chargeback rate
18. `merchant_refund_rate` — Aggregate merchant refund rate
19. `payment_method_risk_weight` — Payment instrument baseline risk weight

---



## 🗂️ Project Structure

```
razorguard-ai/
├── frontend/                     # Modern React SPA Command Center
│   ├── src/
│   │   ├── api/                  # Typed API Client & Contract Definitions
│   │   ├── components/layout/    # AppLayout & Responsive Navigation
│   │   ├── components/ui/        # Enterprise Design System (Cards, Modals, Badges, Timeline)
│   │   ├── pages/                # 6 Core Platform Views
│   │   │   ├── RiskOverview.tsx       # KPI Dashboard & Requires Attention Queue
│   │   │   ├── Transactions.tsx       # Real-time Transactions Explorer
│   │   │   ├── Investigation.tsx      # 5-Layer AI & Policy Investigation Engine
│   │   │   ├── Merchants.tsx          # Merchant Risk Intelligence
│   │   │   ├── ModelPerformance.tsx   # ML Governance & Confusion Matrix
│   │   │   └── AuditLogs.tsx          # SOC-2 Aligned Audit Log Query
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── backend/                      # High-Performance FastAPI Backend
│   ├── app/
│   │   ├── api/                  # REST Routers (Risk, Transactions, Merchants, Logs, Metrics)
│   │   ├── models/               # SQLAlchemy 2.0 ORM Models (10 tables)
│   │   ├── schemas/              # Pydantic v2 validation & response schemas
│   │   ├── database/             # PostgreSQL Engine & Session Manager
│   │   └── main.py               # FastAPI Lifespan & Application Core
│   ├── tests/                    # 32 Passing Pytest Unit & Integration Tests
│   ├── Dockerfile
│   └── requirements.txt
├── ml/                           # ML Training & Inference Engine
│   ├── features/                 # Reusable 19-Feature RiskFeaturePipeline
│   ├── training/                 # Chronological 70/15/15 Training Script
│   ├── inference/                # Low-Latency Singleton RiskPredictor & SHAP Explainer
│   ├── models/                   # Serialized Champion & Baseline Joblib Models
│   └── evaluation/artifacts/     # Machine-Readable Canonical Metrics JSON
├── scripts/                      # Utility Scripts & Database Migrations
│   ├── generate_data.py          # 50,000 Synthetic Transaction Generator
│   ├── seed_db.py                # Database Seeder with ML Risk Precomputation
│   └── generate_architecture_diagram.py # Presentation Architecture Generator
├── docs/                         # Documentation & Visual Assets
│   ├── architecture.png          # High-Resolution Architecture Diagram
│   ├── architecture.svg          # Vector Architecture Graphic
│   └── frontend-api-contract.md  # Standardized REST API Contract
├── docker-compose.yml            # Multi-Container PostgreSQL + Backend + Frontend Orchestration
├── pytest.ini                    # Pytest Configuration
├── .env.example                  # Environment Configuration Template
└── README.md
```

---

## ⚡ Quick Start & Run Locally

### Option A: Complete Docker Compose Startup (Recommended)

```bash
# 1. Clean rebuild and startup of Database, Backend & Frontend
docker compose down -v
docker compose build
docker compose up
```

Access the platform:
* **Frontend Command Center**: [http://localhost:5173](http://localhost:5173) (or `http://localhost:3000`)
* **FastAPI Backend Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **Backend Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

---

### Option B: Local Development Setup

#### 1. Setup Backend
```bash
# Clone repository
git clone https://github.com/your-org/razorguard-ai.git
cd razorguard-ai

# Environment & Dependencies
cp .env.example .env
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r backend/requirements.txt

# Generate 50,000 Synthetic Transactions & Train Models
python scripts/generate_data.py
python ml/training/train.py

# Seed Database with Scored Transactions
python scripts/seed_db.py

# Start Backend API
uvicorn app.main:app --app-dir backend --reload --port 8000
```

#### 2. Setup Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 🧪 Automated Testing

Run the full 117-test backend verification suite:
```bash
# Windows PowerShell:
$env:PYTHONPATH="backend;."
python -m pytest backend/tests/ -v

# Linux/macOS:
PYTHONPATH="backend:." pytest backend/tests/ -v
```

**Test Suite Coverage (117/117 Passing)**:
* `test_realtime_events.py` (70 tests): Pydantic event schemas, sanitization, REST ingestion, duplicate suppression, WS manager, broadcast locking.
* `test_realtime_pipeline.py` (15 tests): Online feature store, sliding window velocity (5m, 1h, 24h), anti-leakage temporal ordering, ML scoring, generator controls, Razorpay HMAC webhooks.
* `test_ml_inference.py` (15 tests): Model singleton, SHAP TreeExplainer, exact tier boundaries (0-30 LOW, 31-60 MED, 61-80 HIGH, 81-100 CRIT).
* `test_transactions.py` (4 tests): Transaction creation, pagination, merchant analytics.
* `test_feature_pipeline.py` (3 tests): 19-feature extraction, column ordering, ratio edge-cases.
* `test_risk_api.py` (3 tests): `/api/risk/predict`, `/api/transactions/{id}/risk`, demo cases, metrics.
* `test_data_gen.py` (3 tests): Merchant, customer, and 50k synthetic transaction generation.
* `test_db.py` (2 tests): Full lifecycle persistence, foreign key relationships, audit log linking.
* `test_health.py` (2 tests): Root and health check endpoints.

Verify frontend production TypeScript build:
```bash
npm --prefix frontend run build
```

Run real-time latency & throughput benchmarks:
```bash
python scripts/measure_realtime_performance.py
```

---

## 🔒 Safety, Ethics & Limitations Disclaimer

> **IMPORTANT**:
> 1. **Synthetic Evaluation Data**: RazorGuard AI is developed and evaluated on **100% synthetic, artificially generated payment data** (50,000 records) simulating recognizable risk behaviors. These results demonstrate system capabilities and pipeline architecture but should not be interpreted as production real-world fraud-detection performance.
> 2. **Simulated Financial Actions**: All account actions, quarantine holds, and decline enforcement are strictly **simulated**. No real customer funds, live banking APIs, or live merchant accounts are altered.
> 3. **Compliance-Oriented Controls**: RazorGuard AI implements controls modeled after **SOC-2 Type II and ISO 27001** audit frameworks (immutable event logging, 4-eyes analyst review gates, and explicit before/after state diffs). This design demonstrates auditability; formal certification would be pursued in a production deployment.

---

## 🏆 Hackathon Submission Deliverable

* **Track**: AI Risk Manager
* **Status**: Complete, Hardened & Demo-Ready
* **Repository**: RazorGuard AI
