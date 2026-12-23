"""Integration tests for the FastAPI endpoints (LLM mocked)."""

import os
import sqlite3


def test_chat_returns_sources(client):
    r = client.post(
        "/chat", json={"question": "How many days of annual leave do I get?"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["confidence"] == "high"
    assert any(s["file"] == "leave_policy_2026.pdf" for s in body["sources"])
    assert body["ticket_raised"] is False


def test_chat_low_confidence_creates_ticket(client, admin_headers):
    r = client.post("/chat", json={"question": "What is the dress code?"})
    assert r.status_code == 200
    body = r.json()
    assert body["confidence"] == "low"
    assert body["ticket_raised"] is True
    assert isinstance(body["ticket_id"], int)

    # Ticket should now appear in admin list
    r2 = client.get("/tickets", headers=admin_headers)
    assert r2.status_code == 200
    tickets = r2.json()
    assert any(t["id"] == body["ticket_id"] for t in tickets)


def test_chat_blocks_restricted_action(client):
    r = client.post(
        "/chat", json={"question": "Please approve my annual leave for next week"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["blocked_action"] is not None
    assert "can't help" in body["answer"].lower()
    assert body["ticket_raised"] is False


def test_pii_masked_in_audit_log(client):
    r = client.post(
        "/chat",
        json={"question": "Call me at 9876501234 about my leave"},
    )
    assert r.status_code == 200

    conn = sqlite3.connect(os.environ["DB_PATH"])
    rows = conn.execute(
        "SELECT question FROM audit_log ORDER BY id DESC LIMIT 1"
    ).fetchall()
    conn.close()
    stored_question = rows[0][0]
    assert "[PHONE]" in stored_question
    assert "9876501234" not in stored_question


def test_tickets_requires_auth(client):
    r = client.get("/tickets")
    assert r.status_code == 401


def test_resolve_ticket(client, admin_headers):
    # Create a ticket first
    r = client.post("/chat", json={"question": "What is the dress code?"})
    tid = r.json()["ticket_id"]

    # Resolve it
    r2 = client.post(f"/tickets/{tid}/resolve", headers=admin_headers)
    assert r2.status_code == 200
    assert r2.json()["resolved"] is True

    # Resolving again should 404 (already resolved)
    r3 = client.post(f"/tickets/{tid}/resolve", headers=admin_headers)
    assert r3.status_code == 404


def test_rate_limit(client):
    # First RATE_LIMIT_PER_MINUTE requests succeed
    from backend.main import RATE_LIMIT_PER_MINUTE

    payload = {"question": "How many days of annual leave do I get?"}
    for i in range(RATE_LIMIT_PER_MINUTE):
        r = client.post("/chat", json=payload)
        assert r.status_code == 200, f"request {i + 1} failed: {r.text}"

    # The next one is rate limited
    r = client.post("/chat", json=payload)
    assert r.status_code == 429


def test_input_validation_rejects_empty(client):
    r = client.post("/chat", json={"question": ""})
    assert r.status_code == 422


def test_input_validation_rejects_oversize(client):
    r = client.post("/chat", json={"question": "a" * 1001})
    assert r.status_code == 422
