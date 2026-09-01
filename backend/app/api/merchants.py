"""
Merchant API routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.engine import get_db
from app.models.merchant import Merchant
from app.schemas.schemas import MerchantResponse, MerchantCreate

router = APIRouter(prefix="/api/merchants", tags=["Merchants"])


@router.get("", response_model=list[MerchantResponse])
def list_merchants(
    category: Optional[str] = Query(None, description="Filter by merchant category"),
    risk_tier: Optional[str] = Query(None, description="Filter by risk tier (low/standard/high)"),
    is_flagged: Optional[bool] = Query(None, description="Filter by flagged status"),
    db: Session = Depends(get_db),
):
    """
    List merchants with optional filtering.
    """
    query = db.query(Merchant)

    if category:
        query = query.filter(Merchant.category == category)
    if risk_tier:
        query = query.filter(Merchant.risk_tier == risk_tier)
    if is_flagged is not None:
        query = query.filter(Merchant.is_flagged == is_flagged)

    return query.order_by(desc(Merchant.created_at)).all()


@router.get("/{merchant_id}", response_model=MerchantResponse)
def get_merchant(merchant_id: str, db: Session = Depends(get_db)):
    """
    Get a specific merchant by ID.
    """
    merchant = db.query(Merchant).filter(Merchant.id == merchant_id).first()

    if not merchant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Merchant with ID '{merchant_id}' not found",
        )

    return merchant


@router.post("", response_model=MerchantResponse, status_code=status.HTTP_201_CREATED)
def create_merchant(payload: MerchantCreate, db: Session = Depends(get_db)):
    """
    Create a new merchant profile.
    """
    merchant = Merchant(**payload.model_dump())
    db.add(merchant)
    db.commit()
    db.refresh(merchant)
    return merchant
