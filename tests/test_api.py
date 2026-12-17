import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from apps.main import app


@pytest.fixture()
def client(seeded_db):
    with TestClient(app) as c:
        yield c


def test_transactions_endpoint_lists_seed_data(client):
    r = client.get("/api/transactions")
    assert r.status_code == 200
    assert len(r.json()) == 6


def test_analyze_unknown_transaction_returns_404(client):
    r = client.post("/api/analyze", json={"transaction_id": "nope"})
    assert r.status_code == 404


def test_case_lifecycle_creates_audit_trail(client):
    case_id = client.post("/api/cases", json={"transaction_id": "pay_demo_001"}).json()["case_id"]
    assert case_id.startswith("RVR-")
    client.post("/api/execute", json={"case_id": case_id})
    audit = client.get(f"/api/cases/{case_id}/audit").json()
    assert len(audit) >= 2


def test_webhook_rejects_bad_signature(client):
    r = client.post("/webhooks/razorpay", content=b"{}", headers={"x-razorpay-signature": "bad"})
    assert r.status_code == 400


def test_webhook_accepts_valid_signature(client):
    body = b'{"event":"payment.captured"}'
    sig = hmac.new(b"change-me-in-dashboard", body, hashlib.sha256).hexdigest()
    r = client.post("/webhooks/razorpay", content=body, headers={"x-razorpay-signature": sig})
    assert r.status_code == 200
