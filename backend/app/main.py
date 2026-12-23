"""
RazorGuard AI — FastAPI Application Entrypoint
"Intelligent Risk. Explainable Decisions."

Milestone 1 changes (non-breaking):
  - Version bumped to 2.0.0-m1.
  - New realtime router included via api_router (no other route changes).
  - New ORM models (RealtimeEvent, RealtimePrediction) registered via
    app.models import — tables created by existing Base.metadata.create_all.
"""
import os
import sys
from contextlib import asynccontextmanager

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database.engine import engine
from app.database.base import Base
import app.models  # Ensures ALL models (including Milestone 1 additions) are registered
from app.api import api_router


import asyncio
from app.realtime.event_generator import TransactionGenerator


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Auto-creates all database tables (including new realtime_* tables) on startup.
    Existing tables are not affected — create_all is idempotent.
    Registers the main asyncio event loop with the TransactionGenerator singleton.
    """
    try:
        loop = asyncio.get_running_loop()
        TransactionGenerator.get_instance().set_loop(loop)
    except Exception as e:
        print(f"Warning: Failed to register event loop with generator: {e}")

    try:
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        print(f"Warning: Database auto-migration skipped or deferred: {e}")
    yield


app = FastAPI(
    title="RazorGuard AI",
    description="""
# RazorGuard AI — Merchant Risk Investigation & Response API

**"Intelligent Risk. Explainable Decisions."**

Targeting the **AI Risk Manager** track for the Razorpay AI Buildathon.

### Architecture Pipeline:
`Transaction` ➔ `ML Risk Detection` ➔ `Risk Score` ➔ `Explainability` ➔ `AI Investigation` ➔ `Policy Engine` ➔ `Human Approval` ➔ `Simulated Action` ➔ `Audit Trail`

### Milestone 1 — Real-Time:
`Event Ingest` ➔ `Idempotency Check` ➔ `DB Persist` ➔ `WebSocket Broadcast`

> **Note on Data Safety**: All customer and payment data handled by this API is synthetic defensive risk management data.
    """,
    version="2.0.0-m1",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Configure CORS
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")
allowed_origins = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if allowed_origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include master API router (contains all existing + new realtime routes)
app.include_router(api_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "name": "RazorGuard AI",
        "tagline": "Intelligent Risk. Explainable Decisions.",
        "version": "2.0.0-m1",
        "docs": "/docs",
        "health": "/health",
        "realtime_ws": "/api/realtime/ws",
        "realtime_status": "/api/realtime/status",
    }
