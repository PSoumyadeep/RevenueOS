import json

import pytest

from apps.agent import create_case, execute_case, investigate
from apps.db import get_conn


def _case(cid):
    c = get_conn()
    row = c.execute("SELECT * FROM recovery_cases WHERE id=?", (cid,)).fetchone()
    c.close()
    return dict(row)


def _events(cid):
    c = get_conn()
    rows = c.execute("SELECT event_type FROM audit_logs WHERE case_id=? ORDER BY id", (cid,)).fetchall()
    c.close()
    return [r["event_type"] for r in rows]


def test_unknown_transaction_raises(seeded_db):
    with pytest.raises(ValueError):
        investigate("pay_does_not_exist")


def test_temporary_decline_with_good_history_is_retried(seeded_db):
    result = investigate("pay_demo_001")
    assert result["action"] == "retry_payment"
    assert result["risk"] == "LOW"
    assert "failure appears temporary" in result["explanation"]


def test_confidence_stays_within_bounds(seeded_db):
    c = get_conn()
    ids = [r["id"] for r in c.execute("SELECT id FROM transactions")]
    c.close()
    for tid in ids:
        assert 0.05 <= investigate(tid)["confidence"] <= 0.98


def test_high_value_transaction_is_flagged(seeded_db):
    result = investigate("pay_demo_004")
    assert "high-value transaction" in result["explanation"]
    assert result["action"] != "retry_payment"


def test_guardrail_blocks_high_value_autonomous_action(seeded_db):
    cid, _ = create_case("pay_demo_004")
    execute_case(cid)
    assert _case(cid)["status"] == "ESCALATED"
    assert "GUARDRAIL_BLOCK" in _events(cid)


def test_safe_retry_passes_guardrails_and_is_audited(seeded_db):
    cid, _ = create_case("pay_demo_001")
    execute_case(cid)
    events = _events(cid)
    assert "GUARDRAIL_PASS" in events
    assert "GUARDRAIL_BLOCK" not in events
    c = get_conn()
    tx = c.execute("SELECT retry_count FROM transactions WHERE id='pay_demo_001'").fetchone()
    c.close()
    assert tx["retry_count"] == 1


def test_audit_metadata_is_valid_json(seeded_db):
    cid, _ = create_case("pay_demo_004")
    execute_case(cid)
    c = get_conn()
    rows = c.execute("SELECT metadata FROM audit_logs WHERE case_id=?", (cid,)).fetchall()
    c.close()
    assert rows
    for row in rows:
        json.loads(row["metadata"])
