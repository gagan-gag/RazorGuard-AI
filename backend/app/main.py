"""
RazorGuard AI — FastAPI Application Entrypoint
"Intelligent Risk. Explainable Decisions."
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
import app.models  # Ensures all models are registered with Base.metadata
from app.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Auto-creates database tables on startup if they do not exist.
    """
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

> **Note on Data Safety**: All customer and payment data handled by this API is synthetic defensive risk management data.
    """,
    version="0.1.0",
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

# Include master API router
app.include_router(api_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "name": "RazorGuard AI",
        "tagline": "Intelligent Risk. Explainable Decisions.",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }
