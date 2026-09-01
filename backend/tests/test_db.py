"""
Tests for database models, relationships, and constraints.
"""
import uuid
from datetime import datetime
from app.models.merchant import Merchant
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.models.risk_score import RiskScore
from app.models.investigation import Investigation
from app.models.policy import Policy
from app.models.action import Action
from app.models.audit_log import AuditLog
from app.models.model_version import ModelVersion


def test_merchant_customer_transaction_lifecycle(db_session):
    # 1. Create merchant
    merchant = Merchant(
        id=str(uuid.uuid4()),
        name="Test Gaming Merchant",
        category="gaming",
        country="IN",
        email="support@gamingtest.synth.in",
        risk_tier="standard",
    )
    db_session.add(merchant)
    db_session.commit()

    # 2. Create customer
    customer = Customer(
        id=str(uuid.uuid4()),
        customer_hash="test_hash_abc123",
        country="IN",
        account_age_days=120,
    )
    db_session.add(customer)
    db_session.commit()

    # 3. Create transaction
    txn = Transaction(
        id=str(uuid.uuid4()),
        transaction_ref="txn_test_001",
        merchant_id=merchant.id,
        customer_id=customer.id,
        amount=1499.0,
        currency="INR",
        payment_method="upi",
        status="pending",
        timestamp=datetime.utcnow(),
        is_suspicious=False,
    )
    db_session.add(txn)
    db_session.commit()

    # 4. Query relationships
    saved_txn = db_session.query(Transaction).filter_by(transaction_ref="txn_test_001").first()
    assert saved_txn is not None
    assert saved_txn.merchant.name == "Test Gaming Merchant"
    assert saved_txn.customer.customer_hash == "test_hash_abc123"
    assert saved_txn.amount == 1499.0


def test_risk_score_and_investigation_linking(db_session):
    m_id = str(uuid.uuid4())
    c_id = str(uuid.uuid4())
    t_id = str(uuid.uuid4())

    merchant = Merchant(id=m_id, name="Test Ecom", category="e-commerce", country="IN", email="ecom@test.in")
    customer = Customer(id=c_id, customer_hash="hash_ecom", country="IN")
    txn = Transaction(
        id=t_id,
        transaction_ref="txn_score_001",
        merchant_id=m_id,
        customer_id=c_id,
        amount=55000.0,
        currency="INR",
        payment_method="card",
        status="flagged",
        timestamp=datetime.utcnow(),
        is_suspicious=True,
    )
    db_session.add_all([merchant, customer, txn])
    db_session.commit()

    score = RiskScore(
        transaction_id=t_id,
        risk_score=0.88,
        risk_level="high",
        confidence=0.95,
        requires_investigation=True,
    )
    investigation = Investigation(
        transaction_id=t_id,
        status="open",
        priority="high",
        ai_recommendation="escalate",
    )
    db_session.add_all([score, investigation])
    db_session.commit()

    # Verify back-populates
    queried_txn = db_session.query(Transaction).filter_by(id=t_id).first()
    assert queried_txn.risk_score.risk_score == 0.88
    assert queried_txn.investigation.priority == "high"
