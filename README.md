# 🛡️ RazorGuard AI

> **"Intelligent Risk. Explainable Decisions. Human Governance."**  
> *AI-Powered Transaction Risk Management, SHAP Explainability & Human-in-the-Loop Policy Governance Platform*

Built for the **Razorpay AI Buildathon — AI Risk Manager Track**.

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

## ⏱️ Exact 3–5 Minute Hackathon Demo Walkthrough

When presenting to judges, execute this exact sequence:

1. **0:00 – 0:45 | The First 60 Seconds (Risk Overview Dashboard)**
   * Open `http://localhost:5173`. Point to the 4-Pillar Executive Summary strip:
     * **What**: AI Transaction Risk Management.
     * **Why**: Stop fraud attacks while eliminating false positives.
     * **How**: ML + SHAP + Grounded AI + Deterministic Policy + Human Gate.
     * **Business Value**: ₹450k FP cost saved with 99.6% recall.
   * Point out the **Loss Prevented (₹33.85M)** and **Ecosystem Health Index (24/100)**.
2. **0:45 – 1:30 | The Showcase Anomaly (`RP-DEMO-CRITICAL`)**
   * In the **Requires Attention** queue, click **Investigate** on `RP-DEMO-CRITICAL` (₹185,000).
   * Note the Top Banner: **Risk Score 100/100 (CRITICAL, p=0.9999)**.
   * Walk through the visual 7-step lifecycle stepper at the top of the page.
3. **1:30 – 2:30 | SHAP Explainability & Grounded AI Investigation**
   * **Layer 2 (SHAP TreeExplainer)**: Show exact feature attribution drivers:
     * *Amount Deviation (+14.5x surge, +6.3 pts)*
     * *Device Fingerprint Mismatch (+4.2 pts)*
     * *Velocity Surge (+3.8 pts)*
   * **Layer 3 (AI Risk Investigator)**: Click `[ Run Investigation ]`.
     * Watch live telemetry analysis progress animation.
     * Show structured **Assessment**, **Grounded Evidence Cards**, and **Estimated Exposure (₹175,750)**. Emphasize: *All evidence is grounded in real telemetry — zero hallucinated facts.*
4. **2:30 – 3:15 | Deterministic Policy & Human Approval Gate**
   * **Layer 4 (Policy Chain)**: Point to *Critical Risk Anomaly Policy v1.0* triggering `Action: SIMULATED_HOLD`.
   * **Layer 5 (Human Analyst Gate)**: Click `[ Reject ]` or `[ Approve ]`.
   * Fill analyst verification notes in the confirmation modal and click `[ Confirm & Log Decision ]`.
   * Observe the instant success toast and real-time addition to the **Immutable Audit Timeline**.
5. **3:15 – 4:00 | The False Positive Story (`RP-DEMO-LEGIT-HIGH-VALUE`)**
   * Select `💎 LEGIT HIGH VALUE` in the top scenario picker.
   * Point to the special banner: ₹85,000 cleared with **LOW risk (2/100)** due to 800-day verified account history, 60 clean prior transactions, and zero dispute flags.
   * *Punchline: "Risk detection is NOT simply blocking expensive transactions."*
6. **4:00 – 4:45 | Model Governance & Compliance Audit Trail**
   * Navigate to **Model Performance**: Show canonical confusion matrix (TP: 539, TN: 6,954, FP: 5, FN: 2) and ₹450,797.34 FP cost reduction.
   * Navigate to **Audit Logs**: Inspect the SOC-2 / ISO 27001–aligned chronological audit trail.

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

Run the full 32-test backend verification suite:
```bash
pytest -v
```

**Test Suite Coverage (32/32 Passing)**:
* `test_data_gen.py`: Merchant, customer, and 50k synthetic transaction generation
* `test_db.py`: Full lifecycle persistence, foreign key relationships, audit log linking
* `test_feature_pipeline.py`: 19-feature extraction, column ordering, ratio edge-cases
* `test_health.py`: Root and health check endpoints
* `test_ml_inference.py`: Model singleton, SHAP TreeExplainer, exact tier boundaries (0-30 LOW, 31-60 MED, 61-80 HIGH, 81-100 CRIT)
* `test_risk_api.py`: `/api/risk/predict`, `/api/transactions/{id}/risk`, demo cases, metrics
* `test_transactions.py`: Transaction creation, pagination, merchant analytics

Verify frontend production TypeScript build:
```bash
npm --prefix frontend run build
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
