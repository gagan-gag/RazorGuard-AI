# RazorGuard AI 2.0 — Real-Time Setup & Execution Guide

> **"Intelligent Risk. Explainable Decisions."**  
> Complete local installation, configuration, and execution instructions.

---

## 1. Prerequisites

- **Python**: 3.10+ (Tested on Python 3.11, 3.12, 3.14)
- **Node.js**: 18+ & **npm**: 9+
- **Git**

---

## 2. Environment Configuration

Copy the sample environment file and configure secrets:
```bash
cp .env.example .env
```

### Key Configuration Variables:
```ini
# Application
PROJECT_NAME="RazorGuard AI"
VERSION="2.0.0"
ENVIRONMENT="development"
DEBUG=True

# Database (defaults to SQLite local fallback if unset)
DATABASE_URL=sqlite:///./data/razorguard.db

# Machine Learning Artifacts
MODEL_PATH=ml/models/champion_model.joblib
METRICS_PATH=ml/evaluation/artifacts/metrics.json

# Security & Telemetry Privacy
SECRET_KEY=change-this-to-a-secure-random-string-in-production
TELEMETRY_HMAC_SALT=change-this-salt-to-a-strong-random-key-for-hashing-telemetry

# Razorpay Test Mode Webhook
RAZORPAY_WEBHOOK_SECRET=your_razorpay_webhook_secret_here
```

---

## 3. Backend Setup & Startup

1. **Activate Python Virtual Environment (or use system Python)**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

2. **Install Python Dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Verify Database Initialization & Seed Data**:
   The SQLite database is initialized automatically on FastAPI application startup. If you wish to re-seed demo data:
   ```bash
   python backend/app/seed.py
   ```

4. **Start the FastAPI Backend with WebSocket Support**:
   ```bash
   # From the repository root:
   python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Verify Backend Health**:
   Open [http://localhost:8000/health](http://localhost:8000/health) or [http://localhost:8000/api/realtime/status](http://localhost:8000/api/realtime/status).

---

## 4. Frontend Setup & Startup

1. **Navigate to the frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install Node Dependencies**:
   ```bash
   npm install
   ```

3. **Start the Vite Development Server**:
   ```bash
   npm run dev
   ```
   The frontend runs on [http://localhost:5173](http://localhost:5173).  
   Vite's built-in proxy handles `/api` HTTP and WebSocket (`ws://`) forwarding to backend port 8000.

4. **Build Production Assets**:
   ```bash
   npm run build
   ```

---

## 5. Live Demonstration Quickstart

1. Open your browser to [http://localhost:5173/realtime](http://localhost:5173/realtime) (**Live Monitor**).
2. The Live Monitor shows the real-time WebSocket connection badge (`LIVE`).
3. Click the **Start Simulation** button in the Control Bar, or select a scenario like `Velocity Burst` or `Suspicious High-Value`.
4. Observe the live stream updates:
   - Real-time transactions table auto-scrolling with risk scores.
   - Dynamic KPIs (Processed, High Risk %, Avg Latency ms).
   - Recharts risk tier distribution chart updating without browser refresh.
   - High-risk transactions triggering the instant alert drawer and human investigation links.

---

## 6. Running Tests & Benchmarks

### 6.1 Run Full Backend Test Suite
```bash
# Windows PowerShell:
$env:PYTHONPATH="backend;."
python -m pytest backend/tests/ -v

# Linux/macOS:
PYTHONPATH="backend:." pytest backend/tests/ -v
```

### 6.2 Run End-to-End Performance Measurement Benchmark
```bash
# Measures end-to-end processing latency percentiles (p50, p95, p99) and TPS:
python scripts/measure_realtime_performance.py
```
