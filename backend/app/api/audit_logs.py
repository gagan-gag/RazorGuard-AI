"""
Audit Log API routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.engine import get_db
from app.models.audit_log import AuditLog
from app.schemas.schemas import PaginatedAuditLogsResponse

router = APIRouter(prefix="/api/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=PaginatedAuditLogsResponse)
def list_audit_logs(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Items per page"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    actor: Optional[str] = Query(None, description="Filter by actor name/ID"),
    actor_type: Optional[str] = Query(None, description="Filter by actor type (system/ai/human)"),
    transaction_id: Optional[str] = Query(None, description="Filter by transaction ID"),
    db: Session = Depends(get_db),
):
    """
    List immutable audit log records with filtering and pagination.
    """
    query = db.query(AuditLog)

    if event_type:
        query = query.filter(AuditLog.event_type == event_type)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    if actor_type:
        query = query.filter(AuditLog.actor_type == actor_type)
    if transaction_id:
        query = query.filter(AuditLog.transaction_id == transaction_id)

    total = query.count()
    offset = (page - 1) * page_size
    items = query.order_by(desc(AuditLog.created_at)).offset(offset).limit(page_size).all()

    return PaginatedAuditLogsResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )
