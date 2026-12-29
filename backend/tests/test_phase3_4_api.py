"""Integration tests for Phase 3 & 4 endpoints and strict cross-tenant isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str, full_name: str, biz: str) -> tuple[dict, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPassword!123",
            "preferred_language": "both",
            "business_name": biz,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    ws_list = client.get("/api/v1/workspaces", headers=headers)
    assert ws_list.status_code == 200
    ws_id = ws_list.json()[0]["id"]
    return headers, ws_id


def test_validate_simulate_version_pause_resume_and_idempotency(client: TestClient) -> None:
    headers, ws_id = _auth_headers(client, "owner34@example.com", "Phase34 Owner", "Mavro Bakery")

    created = client.post(
        f"/api/v1/workspaces/{ws_id}/automations",
        headers=headers,
        json={
            "name": "Order & FAQ Helper",
            "template_key": "order_collection",
            "channels": ["website"],
            "capabilities": [
                "answer_questions",
                "collect_customer_details",
                "create_orders",
                "escalate_complaints",
            ],
            "business_info": {
                "business_name": "Mavro Bakery",
                "products_services": "Chocolate Cake, Sourdough Bread",
                "pricing": "Chocolate Cake 1200 BDT, Delivery fee 80 BDT",
                "faqs": "Q: What are your opening hours? A: Open 9 AM – 8 PM daily.",
            },
            "personality": {
                "tone": "friendly",
                "language": "both",
                "response_length": "balanced",
            },
        },
    )
    assert created.status_code == 201, created.text
    aid = created.json()["id"]

    # Validate
    val = client.post(f"/api/v1/workspaces/{ws_id}/automations/{aid}/validate", headers=headers)
    assert val.status_code == 200, val.text
    vdata = val.json()
    assert vdata["valid"] is True
    assert vdata["can_save_version"] is True
    assert vdata["can_live_publish"] is False

    # Simulate FAQ
    sim_faq = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/simulate",
        headers=headers,
        json={"message": "What are your opening hours?"},
    )
    assert sim_faq.status_code == 200, sim_faq.text
    assert sim_faq.json()["knowledge_hit"] is True
    assert "9 AM" in sim_faq.json()["reply"]

    # Save version v1
    ver = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/versions",
        headers=headers,
        json={"change_summary": "Verified FAQ and order flow"},
    )
    assert ver.status_code == 201, ver.text
    assert ver.json()["version_number"] == 1
    assert ver.json()["is_live_published"] is False

    # List versions
    versions = client.get(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/versions", headers=headers
    )
    assert len(versions.json()) == 1

    # Idempotent run via dedupe_key
    run1 = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/runs",
        headers=headers,
        json={
            "message": "What are your opening hours?",
            "dedupe_key": "evt-uniq-001",
            "is_simulation": False,
        },
    )
    assert run1.status_code == 201, run1.text
    run2 = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/runs",
        headers=headers,
        json={
            "message": "What are your opening hours?",
            "dedupe_key": "evt-uniq-001",
            "is_simulation": False,
        },
    )
    assert run2.status_code == 201
    assert run1.json()["id"] == run2.json()["id"]

    # Pause blocks non-simulation run
    paused = client.post(f"/api/v1/workspaces/{ws_id}/automations/{aid}/pause", headers=headers)
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    blocked = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/runs",
        headers=headers,
        json={"message": "hello", "is_simulation": False},
    )
    assert blocked.status_code == 409

    # Resume restores runs
    resumed = client.post(f"/api/v1/workspaces/{ws_id}/automations/{aid}/resume", headers=headers)
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "ready_for_testing"

    # Simulated order flow creates tagged simulated order & lead
    s1 = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/simulate",
        headers=headers,
        json={"message": "I want to order 1 Chocolate Cake"},
    )
    s2 = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/simulate",
        headers=headers,
        json={"message": "Nadia", "conversation_state": s1.json()["conversation_state"]},
    )
    s3 = client.post(
        f"/api/v1/workspaces/{ws_id}/automations/{aid}/simulate",
        headers=headers,
        json={"message": "01812345678", "conversation_state": s2.json()["conversation_state"]},
    )
    assert s3.json()["created_order_code"] is not None

    orders = client.get(f"/api/v1/workspaces/{ws_id}/orders", headers=headers)
    assert len(orders.json()) == 1
    assert orders.json()[0]["is_simulation"] is True

    leads = client.get(f"/api/v1/workspaces/{ws_id}/leads", headers=headers)
    assert len(leads.json()) == 1
    assert leads.json()[0]["is_simulation"] is True

    # Cross-tenant isolation check
    headers_b, ws_b = _auth_headers(client, "intruder34@example.com", "Other User", "Other Biz")
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_id}/automations/{aid}/simulate",
            headers=headers_b,
            json={"message": "steal info"},
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/workspaces/{ws_id}/orders", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/workspaces/{ws_id}/leads", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/workspaces/{ws_b}/orders", headers=headers_b).json() == []
