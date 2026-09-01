"""
Transaction API routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.engine import get_db
from app.models.transaction import Transaction
from app.schemas.schemas import (
    TransactionResponse,
    TransactionCreate,
    PaginatedTransactionsResponse,
)

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.get("", response_model=PaginatedTransactionsResponse)
def list_transactions(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Items per page"),
    merchant_id: Optional[str] = Query(None, description="Filter by merchant ID"),
    customer_id: Optional[str] = Query(None, description="Filter by customer ID"),
    is_suspicious: Optional[bool] = Query(None, description="Filter by suspicious flag"),
    status: Optional[str] = Query(None, description="Filter by transaction status"),
    db: Session = Depends(get_db),
):
    """
    List transactions with pagination, filtering, and ordering.
    """
    query = db.query(Transaction)

    if merchant_id:
        query = query.filter(Transaction.merchant_id == merchant_id)
    if customer_id:
        query = query.filter(Transaction.customer_id == customer_id)
    if is_suspicious is not None:
        query = query.filter(Transaction.is_suspicious == is_suspicious)
    if status:
        query = query.filter(Transaction.status == status)

    total = query.count()
    offset = (page - 1) * page_size
    items = query.order_by(desc(Transaction.timestamp)).offset(offset).limit(page_size).all()

    return PaginatedTransactionsResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(transaction_id: str, db: Session = Depends(get_db)):
    """
    Get a specific transaction by ID or reference.
    """
    transaction = (
        db.query(Transaction)
        .filter(
            (Transaction.id == transaction_id)
            | (Transaction.transaction_ref == transaction_id)
        )
        .first()
    )

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with ID '{transaction_id}' not found",
        )

    return transaction


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    """
    Create a new transaction record.
    """
    transaction = Transaction(**payload.model_dump())
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction
