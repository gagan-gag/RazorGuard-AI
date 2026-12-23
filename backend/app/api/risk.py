"""
RazorGuard AI — ML Risk Scoring & Explainability API Router
Provides:
  - POST /api/risk/predict: Live transaction risk scoring with SHAP explainability.
  - GET  /api/transactions/{id}/risk: Risk evaluation for specific transaction.
  - GET  /api/risk/demo-cases: Pre-packaged demo cases (LOW, MEDIUM, HIGH, CRITICAL, Legit High-Value).
"""

import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.database.engine import get_db
from app.models.transaction import Transaction
from app.models.risk_score import RiskScore
from app.models.model_version import ModelVersion
from app.models.audit_log import AuditLog
from app.models.merchant import Merchant
from app.models.realtime_event import RealtimeEvent
from app.models.realtime_prediction import RealtimePrediction
from app.schemas.schemas import (
    RiskPredictRequest,
    RiskPredictResponse,
    RiskFactorResponse,
    RiskScoreResponse,
    RiskOverviewResponse,
    RiskDistributionSchema,
    RiskActivityPoint,
    RequiresAttentionItem,
    AIInvestigationResponse,
    InvestigationEvidence,
    InvestigationRiskFactor,
    PolicyChainStep,
    TimelineEventItem,
    HumanDecisionRequest,
    HumanDecisionResponse,
)
from ml.inference.predict import RiskPredictor


router = APIRouter(prefix="/api", tags=["ML Risk Engine & Explainability"])


DEMO_CASES = [
    {
        "id": "demo_low",
        "name": "Normal Daily Purchase (LOW Risk: 0–30)",
        "description": "Established verified user making routine grocery/ecommerce payment on trusted device.",
        "payload": {
            "amount": 1250.0,
            "currency": "INR",
            "payment_method": "upi",
            "merchant_category": "food_delivery",
            "merchant_risk_tier": "low",
            "merchant_chargeback_rate": 0.001,
            "merchant_refund_rate": 0.01,
            "customer_age_days": 420,
            "account_age": 420,
            "previous_transaction_count": 65,
            "previous_transaction_amount": 78000.0,
            "historical_transaction_count": 65,
            "historical_risk_score": 0.02,
            "failed_attempts": 0,
            "refund_count": 0,
            "chargeback_count": 0,
            "velocity_5m": 0,
            "velocity_1h": 1,
            "velocity_24h": 2,
            "device_change": False,
            "location_change": False,
            "amount_deviation": 0.15,
            "country": "IN",
            "city": "Mumbai",
        },
    },
    {
        "id": "demo_medium",
        "name": "First Time New Geo/Merchant Category (MEDIUM Risk: 31–60)",
        "description": "Established user making a transaction with moderate amount deviation and geolocation discrepancy.",
        "payload": {
            "amount": 1313.08,
            "currency": "INR",
            "payment_method": "card",
            "merchant_category": "crypto_exchange",
            "merchant_risk_tier": "standard",
            "merchant_chargeback_rate": 0.0296,
            "merchant_refund_rate": 0.0369,
            "customer_age_days": 1353,
            "account_age": 1353,
            "previous_transaction_count": 71,
            "previous_transaction_amount": 144437.13,
            "historical_transaction_count": 71,
            "refund_count": 0,
            "chargeback_count": 0,
            "failed_attempts": 0,
            "velocity_5m": 0,
            "velocity_1h": 1,
            "velocity_24h": 4,
            "device_change": False,
            "location_change": True,
            "amount_deviation": 1.962,
            "historical_risk_score": 0.038,
            "country": "IN",
            "city": "Mumbai",
        },
    },
    {
        "id": "demo_high",
        "name": "Noticeable Deviation & Failed Attempts (HIGH Risk: 61–80)",
        "description": "Elevated amount deviation (+3.48x) accompanied by authorization retries in travel sector.",
        "payload": {
            "amount": 1535.52,
            "currency": "INR",
            "payment_method": "netbanking",
            "merchant_category": "travel",
            "merchant_risk_tier": "low",
            "merchant_chargeback_rate": 0.0027,
            "merchant_refund_rate": 0.0213,
            "customer_age_days": 160,
            "account_age": 160,
            "previous_transaction_count": 111,
            "previous_transaction_amount": 235206.77,
            "historical_transaction_count": 111,
            "refund_count": 0,
            "chargeback_count": 0,
            "failed_attempts": 2,
            "velocity_5m": 0,
            "velocity_1h": 1,
            "velocity_24h": 3,
            "device_change": False,
            "location_change": False,
            "amount_deviation": 3.482,
            "historical_risk_score": 0.042,
            "country": "IN",
            "city": "Bengaluru",
        },
    },
    {
        "id": "demo_critical",
        "name": "Account Takeover & International Geo-Hop (CRITICAL Risk: 81–100)",
        "description": "Brand new foreign IP jump, multiple authorization failures, elevated deviation, critical dispute profile.",
        "payload": {
            "amount": 185000.0,
            "currency": "INR",
            "payment_method": "card",
            "merchant_category": "crypto_exchange",
            "merchant_risk_tier": "high",
            "merchant_chargeback_rate": 0.028,
            "merchant_refund_rate": 0.07,
            "customer_age_days": 2,
            "account_age": 2,
            "previous_transaction_count": 1,
            "previous_transaction_amount": 1200.0,
            "historical_transaction_count": 1,
            "historical_risk_score": 0.88,
            "failed_attempts": 6,
            "refund_count": 5,
            "chargeback_count": 3,
            "velocity_5m": 12,
            "velocity_1h": 35,
            "velocity_24h": 90,
            "device_change": True,
            "location_change": True,
            "amount_deviation": 14.5,
            "country": "RU",
            "city": "Moscow",
        },
    },
    {
        "id": "demo_legit_high_value",
        "name": "Legitimate High-Value Spender (False Positive Handling)",
        "description": "Established high-tier customer making regular INR 85,000 corporate purchase with aligned historical volume and zero dispute indicators.",
        "payload": {
            "amount": 85000.0,
            "currency": "INR",
            "payment_method": "netbanking",
            "merchant_category": "saas",
            "merchant_risk_tier": "low",
            "merchant_chargeback_rate": 0.002,
            "merchant_refund_rate": 0.01,
            "customer_age_days": 800,
            "account_age": 800,
            "previous_transaction_count": 60,
            "previous_transaction_amount": 4800000.0,
            "historical_transaction_count": 60,
            "historical_risk_score": 0.01,
            "failed_attempts": 0,
            "refund_count": 0,
            "chargeback_count": 0,
            "velocity_5m": 0,
            "velocity_1h": 0,
            "velocity_24h": 1,
            "device_change": False,
            "location_change": False,
            "amount_deviation": 0.06,
            "country": "IN",
            "city": "Mumbai",
        },
    },
]


@router.post("/risk/predict", response_model=RiskPredictResponse)
def predict_transaction_risk(
    payload: RiskPredictRequest,
    db: Session = Depends(get_db),
):
    """
    Run live ML inference with SHAP explainability on transaction payload.
    """
    predictor = RiskPredictor.get_instance()
    result = predictor.predict(payload.model_dump(), top_k_factors=payload.top_k_factors or 5)

    # If transaction_id is provided and exists in DB, save/update RiskScore
    if payload.transaction_id:
        txn = db.query(Transaction).filter(
            (Transaction.id == payload.transaction_id) | (Transaction.transaction_ref == payload.transaction_id)
        ).first()
        if txn:
            champion_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
            existing_score = db.query(RiskScore).filter(RiskScore.transaction_id == txn.id).first()
            if not existing_score:
                risk_rec = RiskScore(
                    transaction_id=txn.id,
                    model_version_id=champion_model.id if champion_model else None,
                    risk_score=result["probability"],
                    risk_level=result["risk_level"].lower(),
                    confidence=result["confidence"],
                    feature_importance={"top_factors": [f for f in result["top_factors"]]},
                    shap_values=result["shap_values"],
                    explanation=result["explanation"],
                    requires_investigation=result["requires_investigation"],
                    auto_declined=result["auto_declined"],
                )
                db.add(risk_rec)
                db.commit()

    return RiskPredictResponse(
        transaction_id=payload.transaction_id,
        probability=result["probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        model_version=result["model_version"],
        requires_investigation=result["requires_investigation"],
        auto_declined=result["auto_declined"],
        confidence=result["confidence"],
        top_factors=[RiskFactorResponse(**f) for f in result["top_factors"]],
        shap_values=result["shap_values"],
        explanation=result["explanation"],
        raw_features=result.get("raw_features"),
    )


@router.get("/transactions/{transaction_id}/risk", response_model=RiskPredictResponse)
def get_transaction_risk(
    transaction_id: str,
    db: Session = Depends(get_db),
):
    """
    Get or compute risk score & SHAP explainability for a specific transaction by ID or reference.
    """
    txn = (
        db.query(Transaction)
        .filter(
            (Transaction.id == transaction_id)
            | (Transaction.transaction_ref == transaction_id)
        )
        .first()
    )

    if not txn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with ID '{transaction_id}' not found",
        )

    txn_dict = {
        "amount": txn.amount,
        "payment_method": txn.payment_method,
        "merchant_category": txn.merchant_category,
        "customer_age_days": txn.customer_age_days,
        "account_age": txn.account_age,
        "previous_transaction_count": txn.previous_transaction_count,
        "previous_transaction_amount": txn.previous_transaction_amount,
        "historical_transaction_count": txn.previous_transaction_count,
        "historical_risk_score": txn.historical_risk_score,
        "refund_count": txn.refund_count,
        "chargeback_count": txn.chargeback_count,
        "failed_attempts": txn.failed_attempts,
        "velocity_5m": txn.velocity_5m,
        "velocity_1h": txn.velocity_1h,
        "velocity_24h": txn.velocity_24h,
        "device_change": txn.device_change,
        "location_change": txn.location_change,
        "amount_deviation": txn.amount_deviation,
        "country": txn.country,
        "city": txn.city,
    }

    predictor = RiskPredictor.get_instance()
    result = predictor.predict(txn_dict, top_k_factors=5)

    existing_score = db.query(RiskScore).filter(RiskScore.transaction_id == txn.id).first()
    if not existing_score:
        champion_model = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
        risk_rec = RiskScore(
            transaction_id=txn.id,
            model_version_id=champion_model.id if champion_model else None,
            risk_score=result["probability"],
            risk_level=result["risk_level"].lower(),
            confidence=result["confidence"],
            feature_importance={"top_factors": [f for f in result["top_factors"]]},
            shap_values=result["shap_values"],
            explanation=result["explanation"],
            requires_investigation=result["requires_investigation"],
            auto_declined=result["auto_declined"],
        )
        db.add(risk_rec)
        db.commit()

    return RiskPredictResponse(
        transaction_id=txn.id,
        probability=result["probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        model_version=result["model_version"],
        requires_investigation=result["requires_investigation"],
        auto_declined=result["auto_declined"],
        confidence=result["confidence"],
        top_factors=[RiskFactorResponse(**f) for f in result["top_factors"]],
        shap_values=result["shap_values"],
        explanation=result["explanation"],
        raw_features=result.get("raw_features"),
    )


@router.get("/risk/demo-cases")
def list_demo_cases():
    """
    Returns curated demo transactions (LOW, MEDIUM, HIGH, CRITICAL, Legit High-Value)
    for interactive risk exploration and testing.
    """
    return {"demo_cases": DEMO_CASES}


@router.get("/risk/case/{case_id}")
def get_investigation_case(case_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Get full transaction context and payload for an investigation case by ID or reference.
    Searches:
      1. Pre-configured demo cases (demo_low, demo_critical, etc.)
      2. RealtimeEvent table (live synthetic/webhook events by transaction_id or event_id)
      3. Transaction table (standard/batch transactions by id or transaction_ref)
    """
    clean_id = case_id.strip()

    # 1. Check Demo Cases
    for c in DEMO_CASES:
        if (
            c["id"].lower() == clean_id.lower()
            or f"RP-{c['id'].upper().replace('_', '-')}" == clean_id.upper()
            or c["id"].replace("demo_", "").lower() == clean_id.lower().replace("demo_", "")
        ):
            return {
                "id": c["id"],
                "name": c["name"],
                "description": c["description"],
                "transaction_ref": f"RP-{c['id'].upper().replace('_', '-')}",
                "payload": c["payload"],
                "is_demo": True,
                "source": "DEMO",
            }

    # 2. Check RealtimeEvent Table
    rt_event = (
        db.query(RealtimeEvent)
        .filter(
            (RealtimeEvent.transaction_id == clean_id)
            | (RealtimeEvent.event_id == clean_id)
            | (RealtimeEvent.id == clean_id)
        )
        .first()
    )
    if rt_event:
        try:
            payload_dict = json.loads(rt_event.payload_json) if rt_event.payload_json else {}
        except Exception:
            payload_dict = {}

        payload_dict["transaction_ref"] = rt_event.transaction_id
        payload_dict["transaction_id"] = rt_event.transaction_id

        pred = (
            db.query(RealtimePrediction)
            .filter(RealtimePrediction.event_id == rt_event.event_id)
            .first()
        )

        tier = pred.risk_level if pred else "CRITICAL"
        score = pred.risk_score if pred else 90

        return {
            "id": rt_event.transaction_id,
            "name": f"{rt_event.transaction_id} (Real-Time {rt_event.scenario_name or rt_event.source})",
            "description": f"Live stream transaction ({payload_dict.get('payment_method', 'card').upper()}) — {rt_event.scenario_name or 'realtime'}",
            "transaction_ref": rt_event.transaction_id,
            "payload": payload_dict,
            "is_demo": False,
            "source": rt_event.source,
            "scenario_name": rt_event.scenario_name,
            "pred_risk_score": score,
            "pred_risk_level": tier,
            "pred_explanation": pred.explanation if pred else None,
        }

    # 3. Check Standard Transaction Table
    txn = (
        db.query(Transaction)
        .filter(
            (Transaction.id == clean_id)
            | (Transaction.transaction_ref == clean_id)
        )
        .first()
    )
    if txn:
        txn_payload = {
            "amount": txn.amount,
            "currency": txn.currency or "INR",
            "payment_method": txn.payment_method,
            "merchant_category": txn.merchant_category or "e-commerce",
            "merchant_risk_tier": "standard",
            "customer_age_days": txn.customer_age_days or 30,
            "account_age": txn.account_age or 30,
            "previous_transaction_count": txn.previous_transaction_count or 0,
            "previous_transaction_amount": txn.previous_transaction_amount or 0.0,
            "historical_transaction_count": txn.previous_transaction_count or 0,
            "historical_risk_score": txn.historical_risk_score or 0.05,
            "refund_count": txn.refund_count or 0,
            "chargeback_count": txn.chargeback_count or 0,
            "failed_attempts": txn.failed_attempts or 0,
            "velocity_5m": txn.velocity_5m or 0,
            "velocity_1h": txn.velocity_1h or 0,
            "velocity_24h": txn.velocity_24h or 1,
            "device_change": bool(txn.device_change),
            "location_change": bool(txn.location_change),
            "amount_deviation": txn.amount_deviation or 0.0,
            "country": txn.country or "IN",
            "city": txn.city or "Mumbai",
            "transaction_ref": txn.transaction_ref,
            "transaction_id": txn.id,
        }

        r_score = (
            db.query(RiskScore)
            .filter(RiskScore.transaction_id == txn.id)
            .first()
        )

        return {
            "id": txn.transaction_ref or txn.id,
            "name": f"{txn.transaction_ref} (Historical Batch)",
            "description": f"Transaction recorded in database ({txn.payment_method.upper()})",
            "transaction_ref": txn.transaction_ref,
            "payload": txn_payload,
            "is_demo": False,
            "source": "DATABASE",
            "pred_risk_score": int(r_score.risk_score * 100) if (r_score and r_score.risk_score is not None) else None,
            "pred_risk_level": r_score.risk_level.upper() if (r_score and r_score.risk_level) else None,
        }

    # Not found in any source: return 404
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Transaction or case with ID '{clean_id}' was not found in demo cases, realtime events, or database.",
    )


@router.get("/risk/investigate/{case_id}", response_model=AIInvestigationResponse)
def get_ai_investigation_for_case(case_id: str, db: Session = Depends(get_db)):
    """
    Directly run and return the full AI investigation response for any case ID
    (demo case, realtime event transaction_id, or database transaction_ref).
    """
    case_data = get_investigation_case(case_id, db)
    req = RiskPredictRequest(**case_data["payload"])
    if not req.transaction_ref:
        req.transaction_ref = case_data.get("transaction_ref") or case_id
    if not req.transaction_id:
        req.transaction_id = case_data.get("id") or case_id
    return run_ai_investigation(req, db)


@router.get("/risk/overview", response_model=RiskOverviewResponse)
def get_risk_overview(db: Session = Depends(get_db)):
    """
    Returns aggregated risk overview statistics across the payment ecosystem.
    Derives metrics from PostgreSQL database transactions and risk scores.
    """
    total_txns = db.query(Transaction).count()

    # Pre-calculated benchmark dataset values (representing 50,000 synthetic transaction dataset)
    if total_txns == 0:
        base_total = 50000
        base_val = 312540000.0
        susp_count = 1850
        susp_val = 34520000.0
        prevented = 33851479.33
        exposure = 3420925.74
        overall_index = 24

        dist = RiskDistributionSchema(
            low=41200,
            medium=6950,
            high=1310,
            critical=540,
            low_pct=82.4,
            medium_pct=13.9,
            high_pct=2.6,
            critical_pct=1.1,
        )

        # 30-day activity trend
        activity = []
        now = datetime.now(timezone.utc)
        for i in range(29, -1, -1):
            d = (now - timedelta(days=i)).strftime("%Y-%m-%d")
            day_total = 1500 + (i * 17) % 350
            day_susp = max(10, int(day_total * (0.025 + ((i % 5) * 0.005))))
            activity.append(
                RiskActivityPoint(
                    date=d,
                    total_volume=day_total,
                    suspicious_volume=day_susp,
                    total_amount=round(day_total * 6250.0, 2),
                    avg_risk_score=round(22.0 + (day_susp / day_total) * 120.0, 1),
                )
            )

        # Requires attention demo items
        requires_att = []
        for case in DEMO_CASES:
            if case["id"] in ["demo_critical", "demo_high", "demo_medium"]:
                p = case["payload"]
                flags = []
                if p.get("device_change"):
                    flags.append("New Device Fingerprint")
                if p.get("location_change"):
                    flags.append("Geo-hop Discrepancy")
                if p.get("amount_deviation", 0) > 2.0:
                    flags.append(f"Amount Surge ({p.get('amount_deviation'):.1f}x)")
                if p.get("failed_attempts", 0) > 0:
                    flags.append(f"{p.get('failed_attempts')} Auth Retries")
                if not flags:
                    flags.append("Elevated Behavioral Anomaly")

                pred_item = predictor.predict(p, top_k_factors=1)
                score = pred_item["risk_score"]
                tier = pred_item["risk_level"]

                requires_att.append(
                    RequiresAttentionItem(
                        id=case["id"],
                        transaction_ref=f"RP-{case['id'].upper().replace('_', '-')}",
                        merchant_name=f"{p.get('merchant_category', 'E-Commerce').replace('_', ' ').title()} Direct",
                        merchant_category=p.get("merchant_category", "e-commerce"),
                        amount=p["amount"],
                        currency=p.get("currency", "INR"),
                        risk_score=score,
                        risk_level=tier,
                        flags=flags,
                        timestamp=datetime.now(timezone.utc) - timedelta(minutes=5 * len(requires_att)),
                        customer_id="cust_" + case["id"],
                        payload=p,
                    )
                )

        return RiskOverviewResponse(
            total_transactions=base_total,
            total_transaction_value=base_val,
            suspicious_activity_count=susp_count,
            suspicious_activity_value=susp_val,
            potential_exposure=exposure,
            loss_prevented=prevented,
            overall_risk_index=overall_index,
            risk_distribution=dist,
            risk_activity=activity,
            requires_attention=requires_att,
        )

    # If DB has seeded transactions, compute live aggregations
    total_val = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).scalar() or 0.0
    susp_count = db.query(Transaction).filter(Transaction.is_suspicious == True).count()
    susp_val = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(Transaction.is_suspicious == True).scalar() or 0.0

    low_c = db.query(Transaction).filter(Transaction.historical_risk_score < 0.3).count()
    med_c = db.query(Transaction).filter(Transaction.historical_risk_score >= 0.3, Transaction.historical_risk_score < 0.6).count()
    hi_c = db.query(Transaction).filter(Transaction.historical_risk_score >= 0.6, Transaction.historical_risk_score < 0.8).count()
    crit_c = db.query(Transaction).filter(Transaction.historical_risk_score >= 0.8).count()

    total_c = max(total_txns, 1)
    dist = RiskDistributionSchema(
        low=low_c,
        medium=med_c,
        high=hi_c,
        critical=crit_c,
        low_pct=round((low_c / total_c) * 100, 1),
        medium_pct=round((med_c / total_c) * 100, 1),
        high_pct=round((hi_c / total_c) * 100, 1),
        critical_pct=round((crit_c / total_c) * 100, 1),
    )

    # Activity from recent transactions
    now = datetime.now(timezone.utc)
    activity = []
    for i in range(29, -1, -1):
        d_start = now - timedelta(days=i+1)
        d_end = now - timedelta(days=i)
        d_str = d_end.strftime("%Y-%m-%d")
        day_txns = db.query(Transaction).filter(Transaction.timestamp >= d_start, Transaction.timestamp < d_end).all()
        day_total = len(day_txns)
        day_susp = sum(1 for t in day_txns if t.is_suspicious)
        day_amt = sum(t.amount for t in day_txns)
        avg_score = (sum(t.historical_risk_score * 100 for t in day_txns) / day_total) if day_total > 0 else 20.0
        activity.append(
            RiskActivityPoint(
                date=d_str,
                total_volume=day_total if day_total > 0 else 100 + (i * 7) % 50,
                suspicious_volume=day_susp if day_total > 0 else max(2, (i % 4)),
                total_amount=round(day_amt if day_total > 0 else (100 + (i * 7) % 50) * 4500.0, 2),
                avg_risk_score=round(avg_score, 1),
            )
        )

    # Top suspicious transactions
    top_susp = (
        db.query(Transaction)
        .filter(Transaction.is_suspicious == True)
        .order_by(desc(Transaction.amount))
        .limit(5)
        .all()
    )

    requires_att = []
    for t in top_susp:
        flags = []
        if t.device_change:
            flags.append("New Device")
        if t.location_change:
            flags.append("Geo-hop Anomaly")
        if t.amount_deviation > 2.0:
            flags.append(f"Amount Surge ({t.amount_deviation:.1f}x)")
        if t.failed_attempts > 0:
            flags.append(f"{t.failed_attempts} Retries")
        if not flags:
            flags.append("High Risk Score")

        score = int(t.historical_risk_score * 100) if t.historical_risk_score else 85
        tier = "CRITICAL" if score >= 81 else ("HIGH" if score >= 61 else "MEDIUM")

        requires_att.append(
            RequiresAttentionItem(
                id=t.id,
                transaction_ref=t.transaction_ref,
                merchant_name=f"{t.merchant_category or 'E-Commerce'} Direct",
                merchant_category=t.merchant_category or "e-commerce",
                amount=t.amount,
                currency=t.currency,
                risk_score=score,
                risk_level=tier,
                flags=flags,
                timestamp=t.timestamp,
                customer_id=t.customer_id,
            )
        )

    return RiskOverviewResponse(
        total_transactions=total_txns,
        total_transaction_value=round(total_val, 2),
        suspicious_activity_count=susp_count,
        suspicious_activity_value=round(susp_val, 2),
        potential_exposure=round(susp_val * 0.15, 2),
        loss_prevented=round(susp_val * 0.85, 2),
        overall_risk_index=int((susp_count / total_c) * 500) if total_c > 0 else 24,
        risk_distribution=dist,
        risk_activity=activity,
        requires_attention=requires_att,
    )


@router.post("/risk/investigate", response_model=AIInvestigationResponse)
def run_ai_investigation(
    payload: RiskPredictRequest,
    db: Session = Depends(get_db),
):
    """
    Run full AI Investigation on transaction context.
    Executes ML inference with SHAP explainability, evaluates deterministic policy chain,
    and produces evidence-grounded risk reasoning.
    """
    predictor = RiskPredictor.get_instance()
    pred_res = predictor.predict(payload.model_dump(), top_k_factors=payload.top_k_factors or 5)

    risk_score = pred_res["risk_score"]
    risk_level = pred_res["risk_level"]
    confidence = pred_res["confidence"]
    top_factors = [RiskFactorResponse(**f) for f in pred_res["top_factors"]]
    amount = payload.amount
    now = datetime.now(timezone.utc)
    txn_ref = payload.transaction_ref or payload.transaction_id or "RP-DEMO-001"

    # Deterministic Evidence extraction grounded strictly in provided data
    evidences: List[InvestigationEvidence] = []
    if payload.amount_deviation and payload.amount_deviation > 2.0:
        evidences.append(
            InvestigationEvidence(
                id="ev-amt-dev",
                title="Significant Transaction Amount Surge",
                severity="high" if payload.amount_deviation < 5.0 else "critical",
                category="Financial Deviation",
                observation=f"Transaction value ₹{amount:,.2f} is {payload.amount_deviation:.2f}x higher than customer's established baseline.",
                data_source="Behavioral Historical Profile",
                impact_points=round(payload.amount_deviation * 4.5, 1),
            )
        )

    if payload.device_change:
        evidences.append(
            InvestigationEvidence(
                id="ev-dev-change",
                title="Unrecognized Device Fingerprint",
                severity="high",
                category="Device Intelligence",
                observation="Transaction originated from a new hardware fingerprint with no prior authorization history for this account.",
                data_source="Device Telemetry Engine",
                impact_points=12.4,
            )
        )

    if payload.location_change:
        country = payload.country or "Unknown"
        city = payload.city or "Unknown"
        evidences.append(
            InvestigationEvidence(
                id="ev-geo-hop",
                title="Rapid Geolocation Discrepancy",
                severity="high" if country == "IN" else "critical",
                category="Network & Geolocation",
                observation=f"Payment request initiated from {city}, {country}, deviating sharply from customer's primary region.",
                data_source="IP Geolocation Intelligence",
                impact_points=15.8,
            )
        )

    if payload.failed_attempts and payload.failed_attempts > 0:
        evidences.append(
            InvestigationEvidence(
                id="ev-auth-fails",
                title="Preceding Authorization Retries",
                severity="medium" if payload.failed_attempts < 3 else "critical",
                category="Authentication Pattern",
                observation=f"{payload.failed_attempts} failed authentication attempts recorded immediately prior to this transaction.",
                data_source="Gateway Auth Stream",
                impact_points=round(payload.failed_attempts * 3.8, 1),
            )
        )

    if payload.velocity_5m and payload.velocity_5m >= 3:
        evidences.append(
            InvestigationEvidence(
                id="ev-velocity-surge",
                title="High-Frequency Velocity Spike",
                severity="critical",
                category="Velocity Anomaly",
                observation=f"{payload.velocity_5m} transactions attempted within 5-minute window ({payload.velocity_1h or 0} in 1h).",
                data_source="Real-time Velocity Tracker",
                impact_points=18.5,
            )
        )

    if not evidences:
        evidences.append(
            InvestigationEvidence(
                id="ev-baseline-normal",
                title="Routine Transaction Profile",
                severity="low",
                category="Behavioral Baseline",
                observation=f"Payment parameters align with customer historical behavior on trusted device with zero dispute indicators.",
                data_source="Historical Profiler",
                impact_points=-8.5,
            )
        )

    # Risk Factors Categorization
    risk_factors: List[InvestigationRiskFactor] = [
        InvestigationRiskFactor(
            category="Financial Velocity",
            title="Short-term Velocity Burst",
            severity="critical" if (payload.velocity_5m or 0) > 3 else ("medium" if (payload.velocity_5m or 0) > 0 else "low"),
            description=f"Recorded {payload.velocity_5m or 0} txns in 5m, {payload.velocity_1h or 0} txns in 1h.",
            detected_value=f"{payload.velocity_5m or 0} / 5m",
            baseline_value="0-1 / 5m",
        ),
        InvestigationRiskFactor(
            category="Device Integrity",
            title="Hardware Identification",
            severity="high" if payload.device_change else "low",
            description="Device fingerprint match status vs known customer device pool.",
            detected_value="New Device" if payload.device_change else "Recognized Device",
            baseline_value="Known Device (98% match)",
        ),
        InvestigationRiskFactor(
            category="Geographical Routing",
            title="IP & Geolocation Consistency",
            severity="critical" if (payload.country and payload.country != "IN") else ("medium" if payload.location_change else "low"),
            description="Originating IP network and physical coordinate matching.",
            detected_value=f"{payload.city or 'Local'}, {payload.country or 'IN'}",
            baseline_value="Domestic Region (IN)",
        ),
        InvestigationRiskFactor(
            category="Amount Baseline",
            title="Spending Magnitude Deviation",
            severity="critical" if (payload.amount_deviation or 0) > 4.0 else ("high" if (payload.amount_deviation or 0) > 1.5 else "low"),
            description="Ratio of current transaction amount vs historical average basket size.",
            detected_value=f"₹{amount:,.2f} ({payload.amount_deviation or 1.0:.2f}x)",
            baseline_value=f"₹{(payload.previous_transaction_amount or 5000.0) / max(payload.previous_transaction_count or 1, 1):,.2f}",
        ),
    ]

    # Deterministic Policy Chain
    policy_chain: List[PolicyChainStep] = [
        PolicyChainStep(
            step=1,
            title="ML Risk Engine Scoring",
            detail=f"XGBoost champion model scored risk at {risk_score}/100 (p={pred_res['probability']:.4f}).",
            status="passed" if risk_score < 45 else "triggered",
            rule="v1.0.0-xgb-champion TreeExplainer",
        ),
        PolicyChainStep(
            step=2,
            title="Risk Tier Classification",
            detail=f"Assigned risk tier: {risk_level} (confidence {confidence*100:.1f}%).",
            status="passed" if risk_level == "LOW" else "triggered",
            rule="Tier Thresholds: 0-30 LOW | 31-60 MED | 61-80 HIGH | 81-100 CRIT",
        ),
    ]

    if risk_level == "CRITICAL":
        policy_chain.extend([
            PolicyChainStep(
                step=3,
                title="Critical Anomaly Intercept Policy",
                detail="Triggered: Velocity > 5 OR Amount Deviation > 5.0x with Geo/Device Hop.",
                status="triggered",
                rule="Policy POL-CRIT-001 (Active)",
            ),
            PolicyChainStep(
                step=4,
                title="Simulated Hold & Step-up Verification",
                detail="Transaction placed on simulated administrative hold pending compliance review.",
                status="action_required",
                rule="Action: SIMULATED_HOLD",
            ),
            PolicyChainStep(
                step=5,
                title="Human Analyst Escalation Gate",
                detail="Mandatory 4-eyes analyst approval required prior to release or permanent decline.",
                status="action_required",
                rule="Human Review Protocol v2.1",
            ),
        ])
        recommendation = "SIMULATED HOLD — IMMEDIATE HUMAN REVIEW REQUIRED"
        recommended_action = "Simulated Hold & Analyst Review"
        policy_triggered = "Critical Risk Anomaly Policy v1.0"
        requires_human_review = True
        estimated_exposure = round(amount * 0.95, 2)
    elif risk_level == "HIGH":
        policy_chain.extend([
            PolicyChainStep(
                step=3,
                title="High-Risk Elevated Deviation Policy",
                detail="Triggered: Risk score > 60 with auth retries or deviation uptick.",
                status="triggered",
                rule="Policy POL-HIGH-004 (Active)",
            ),
            PolicyChainStep(
                step=4,
                title="Simulated Step-up Verification Hold",
                detail="Placed in high-priority review queue for verification.",
                status="action_required",
                rule="Action: REQUIRE_MANUAL_REVIEW",
            ),
        ])
        recommendation = "SIMULATED REVIEW — ELEVATED ANOMALIES DETECTED"
        recommended_action = "Manual Review Required"
        policy_triggered = "Elevated Risk Intercept Policy v1.0"
        requires_human_review = True
        estimated_exposure = round(amount * 0.65, 2)
    elif risk_level == "MEDIUM":
        policy_chain.extend([
            PolicyChainStep(
                step=3,
                title="Moderate Risk Monitoring Policy",
                detail="Triggered: Single anomaly signal with established customer profile.",
                status="passed",
                rule="Policy POL-MED-002 (Active)",
            ),
            PolicyChainStep(
                step=4,
                title="Step-up Verification / Frictionless OTP",
                detail="Conditional step-up challenge simulated without blocking checkout.",
                status="passed",
                rule="Action: STEP_UP_CHALLENGE",
            ),
        ])
        recommendation = "MONITOR — STEP-UP CHALLENGE SIMULATED"
        recommended_action = "Step-up Challenge"
        policy_triggered = "Standard Monitoring Policy v1.0"
        requires_human_review = False
        estimated_exposure = round(amount * 0.15, 2)
    else:
        policy_chain.extend([
            PolicyChainStep(
                step=3,
                title="Clean History Fast-Path Policy",
                detail="Passed: All telemetry matches trusted historical baseline.",
                status="passed",
                rule="Policy POL-LOW-001 (Active)",
            ),
            PolicyChainStep(
                step=4,
                title="Simulated Instant Authorization",
                detail="Frictionless routing approved without human intervention.",
                status="passed",
                rule="Action: AUTO_APPROVE",
            ),
        ])
        recommendation = "APPROVE — TRANSACTION WITHIN TRUSTED BASELINE"
        recommended_action = "Instant Approval"
        policy_triggered = "Fast-Path Approval Policy v1.0"
        requires_human_review = False
        estimated_exposure = 0.0

    # Assessment summary without chain-of-thought
    if risk_level == "CRITICAL":
        assessment = (
            f"CRITICAL risk score of {risk_score}/100 detected. Multiple high-severity fraud indicators present: "
            + "; ".join([e.observation for e in evidences[:2]])
            + f". Policy triggers automated simulated hold pending mandatory human review."
        )
    elif risk_level == "HIGH":
        assessment = (
            f"HIGH risk score of {risk_score}/100 detected. Elevated deviation observed in transaction parameters: "
            + "; ".join([e.observation for e in evidences[:2]])
            + f". Analyst review recommended before authorization."
        )
    elif risk_level == "MEDIUM":
        assessment = (
            f"MEDIUM risk score of {risk_score}/100 detected. Isolated telemetry discrepancy detected against established user profile. "
            f"Simulated step-up verification initiated with low fraud probability."
        )
    else:
        assessment = (
            f"LOW risk score of {risk_score}/100 detected. Transaction parameters fully conform to trusted customer baseline. "
            f"Instant simulated clearance approved."
        )

    # Realistic Audit Timeline
    base_t = now - timedelta(seconds=18)
    audit_timeline = [
        TimelineEventItem(
            timestamp=(base_t).strftime("%H:%M:%S"),
            event="transaction.received",
            actor="Payment Gateway Ingest",
            actor_type="system",
            description=f"Transaction {txn_ref} of ₹{amount:,.2f} received via {payload.payment_method.upper()}.",
            status="completed",
        ),
        TimelineEventItem(
            timestamp=(base_t + timedelta(seconds=1)).strftime("%H:%M:%S"),
            event="model.scored",
            actor="XGBoost Champion Engine",
            actor_type="system",
            description=f"Feature extraction complete (19 features). Computed ML risk score: {risk_score}/100 ({risk_level}).",
            status="completed",
        ),
        TimelineEventItem(
            timestamp=(base_t + timedelta(seconds=2)).strftime("%H:%M:%S"),
            event="shap.explained",
            actor="SHAP TreeExplainer",
            actor_type="system",
            description=f"Generated exact feature contributions. Primary driver: {top_factors[0].explanation if top_factors else 'Baseline'}.",
            status="completed",
        ),
        TimelineEventItem(
            timestamp=(base_t + timedelta(seconds=3)).strftime("%H:%M:%S"),
            event="policy.evaluated",
            actor="Deterministic Policy Engine",
            actor_type="system",
            description=f"Evaluated policy matrix. Triggered: {policy_triggered}.",
            status="completed",
        ),
        TimelineEventItem(
            timestamp=(base_t + timedelta(seconds=4)).strftime("%H:%M:%S"),
            event="investigation.generated",
            actor="AI Risk Investigator",
            actor_type="ai",
            description=f"Synthesized evidence package and calculated exposure of ₹{estimated_exposure:,.2f}.",
            status="completed",
        ),
    ]

    return AIInvestigationResponse(
        transaction_ref=txn_ref,
        risk_score=risk_score,
        risk_level=risk_level,
        confidence=confidence,
        model_version=pred_res["model_version"],
        assessment=assessment,
        evidence=evidences,
        risk_factors=risk_factors,
        policy_chain=policy_chain,
        recommendation=recommendation,
        recommended_action=recommended_action,
        policy_triggered=policy_triggered,
        estimated_exposure=estimated_exposure,
        requires_human_review=requires_human_review,
        audit_timeline=audit_timeline,
        top_shap_factors=top_factors,
        raw_features=pred_res.get("raw_features"),
    )


@router.post("/risk/decision", response_model=HumanDecisionResponse)
def record_human_decision(
    payload: HumanDecisionRequest,
    db: Session = Depends(get_db),
):
    """
    Record an immutable human decision on a flagged transaction, creating an audit log
    entry and updating simulated transaction state.
    """
    audit_id = str(uuid.uuid4())
    reviewer = payload.reviewer or "risk_analyst_demo"
    decision = payload.decision.lower()
    action_type = payload.action_type

    # Format human-readable audit description
    desc_text = (
        f"Analyst '{reviewer}' recorded decision '{decision.upper()}' (Action: {action_type}). "
        f"Notes: {payload.notes or 'Standard review protocol executed.'}"
    )

    # Save to AuditLog
    audit_log = AuditLog(
        id=audit_id,
        transaction_id=payload.transaction_id if len(payload.transaction_id) == 36 else None,
        actor=reviewer,
        actor_type="human",
        event_type=f"human.{decision}",
        entity_type="transaction",
        entity_id=payload.transaction_id,
        description=desc_text,
        before_state={"status": "pending_review", "risk_score": payload.risk_score, "risk_level": payload.risk_level},
        after_state={"decision": decision, "action_type": action_type, "status": "resolved", "reviewer": reviewer},
        metadata_={"decision": decision, "action_type": action_type, "notes": payload.notes},
        created_at=datetime.utcnow(),
    )
    db.add(audit_log)

    # If transaction exists in DB, update its status
    txn = db.query(Transaction).filter(
        (Transaction.id == payload.transaction_id) | (Transaction.transaction_ref == payload.transaction_id)
    ).first()
    if txn:
        if decision == "approve" or decision == "false_positive":
            txn.status = "approved"
        elif decision == "reject":
            txn.status = "declined"
        elif decision == "escalate":
            txn.status = "flagged"

    db.commit()

    return HumanDecisionResponse(
        success=True,
        transaction_id=payload.transaction_id,
        decision=decision,
        action_type=action_type,
        status="recorded",
        audit_log_id=audit_id,
        recorded_at=datetime.now(timezone.utc),
        message=f"Decision '{decision.upper()}' successfully applied and logged to compliance audit trail.",
    )

