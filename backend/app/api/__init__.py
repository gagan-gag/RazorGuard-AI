"""
RazorGuard AI — API Routers Package
Existing routers are unchanged. Realtime router added for Milestone 1.
"""
from fastapi import APIRouter
from app.api.health import router as health_router
from app.api.transactions import router as transactions_router
from app.api.merchants import router as merchants_router
from app.api.audit_logs import router as audit_logs_router
from app.api.model_metrics import router as model_metrics_router
from app.api.risk import router as risk_router
# ── Milestone 1 ──────────────────────────────────────────────────────────────
from app.api.realtime import router as realtime_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(transactions_router)
api_router.include_router(merchants_router)
api_router.include_router(audit_logs_router)
api_router.include_router(model_metrics_router)
api_router.include_router(risk_router)
api_router.include_router(realtime_router)

__all__ = ["api_router"]
