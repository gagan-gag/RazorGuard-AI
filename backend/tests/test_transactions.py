"""
Tests for transaction and merchant API endpoints.
"""
import uuid
from datetime import datetime
from app.models.merchant import Merchant
from app.models.customer import Customer
from app.models.transaction import Transaction


def test_create_and_get_transaction(client, db_session):
    # Setup merchant and customer in DB
    m_id = str(uuid.uuid4())
    c_id = str(uuid.uuid4())
    merchant = Merchant(id=m_id, name="Test Merchant", category="saas", country="IN", email="saas@test.in")
    customer = Customer(id=c_id, customer_hash="cust_hash_1", country="IN")
    db_session.add_all([merchant, customer])
    db_session.commit()

    # Create transaction via API
    payload = {
        "transaction_ref": "txn_api_test_999",
        "merchant_id": m_id,
        "customer_id": c_id,
        "amount": 2500.0,
        "currency": "INR",
        "payment_method": "upi",
        "status": "approved",
        "timestamp": datetime.utcnow().isoformat(),
        "is_suspicious": False,
    }
    create_res = client.post("/api/transactions", json=payload)
    assert create_res.status_code == 201
    created_data = create_res.json()
    assert created_data["transaction_ref"] == "txn_api_test_999"
    txn_id = created_data["id"]

    # Get by ID
    get_res = client.get(f"/api/transactions/{txn_id}")
    assert get_res.status_code == 200
    assert get_res.json()["amount"] == 2500.0

    # List endpoint pagination
    list_res = client.get("/api/transactions?page=1&page_size=10")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert len(list_data["items"]) >= 1


def test_transaction_not_found(client):
    response = client.get(f"/api/transactions/{uuid.uuid4()}")
    assert response.status_code == 404


def test_merchant_endpoints(client, db_session):
    m_id = str(uuid.uuid4())
    merchant = Merchant(id=m_id, name="Travel Booker", category="travel", country="IN", email="travel@test.in")
    db_session.add(merchant)
    db_session.commit()

    # List merchants
    res = client.get("/api/merchants")
    assert res.status_code == 200
    merchants = res.json()
    assert any(m["id"] == m_id for m in merchants)

    # Get merchant by ID
    get_res = client.get(f"/api/merchants/{m_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Travel Booker"
