"""Phase 2 tests: 12 templates, onboarding, Guided Builder drafts, Mode B, RBAC & isolation."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.models.workspace import WorkspaceMember
from tests.conftest import make_client


def _register(client, *, name: str, email: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123",
            "preferred_language": "en",
        },
    )
    assert res.status_code == 201
    return res.json()["user"]


def test_templates_catalog_and_filters(client) -> None:
    res = client.get("/api/v1/templates")
    assert res.status_code == 200
    templates = res.json()
    assert len(templates) == 12
    keys = {t["key"] for t in templates}
    assert "customer_support" in keys
    assert "order_collection" in keys
    assert "custom" in keys

    sales = client.get("/api/v1/templates?goal=sales").json()
    assert sales
    assert all(t["goal"] == "sales" for t in sales)

    search = client.get("/api/v1/templates?q=bakery").json()
    assert any(t["key"] == "order_collection" for t in search)

    detail = client.get("/api/v1/templates/order_collection")
    assert detail.status_code == 200
    wf = detail.json()["default_workflow"]
    assert wf["schema_version"] == "1.0.0"
    assert wf["mode"] == "rule"
    assert wf["entry_node_id"] == "n_trigger"
    assert "guards" in wf and "nodes" in wf and "edges" in wf

    assert client.get("/api/v1/templates/does_not_exist").status_code == 404


def test_onboarding_actions(client) -> None:
    _register(client, name="Nadia", email="nadia@example.com")
    me = client.get("/api/v1/auth/me").json()
    assert me["onboarding_completed_at"] is None
    assert me["onboarding_dismissed_at"] is None

    done = client.post("/api/v1/auth/onboarding", json={"action": "complete"})
    assert done.status_code == 200
    assert done.json()["onboarding_completed_at"] is not None

    reset = client.post("/api/v1/auth/onboarding", json={"action": "reset"})
    assert reset.status_code == 200
    assert reset.json()["onboarding_completed_at"] is None

    dismissed = client.post("/api/v1/auth/onboarding", json={"action": "dismiss"})
    assert dismissed.status_code == 200
    assert dismissed.json()["onboarding_dismissed_at"] is not None


def test_guided_builder_crud_validation_duplicate_and_describe(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    owner = make_client(test_settings, db_session_factory)
    _register(owner, name="Tariq", email="tariq@example.com")
    ws = owner.post(
        "/api/v1/workspaces",
        json={"name": "Dhaka Roasters", "default_language": "both", "timezone": "Asia/Dhaka"},
    ).json()
    ws_id = ws["id"]

    # Mode B English & Bangla matching — honestly discloses rule matcher (no fake AI)
    desc_en = owner.post(
        f"/api/v1/workspaces/{ws_id}/automations/describe",
        json={
            "description": (
                "I want an assistant on my website and Facebook Messenger that answers "
                "questions about our coffee and collects orders."
            ),
            "preferred_language": "en",
        },
    )
    assert desc_en.status_code == 200
    body = desc_en.json()
    assert body["engine_used"] == "template_rule_matcher"
    assert body["ai_available"] is False
    assert body["matched_template"]["key"] == "order_collection"
    assert "website" in body["recommended_channels"]
    assert "messenger" in body["recommended_channels"]
    assert body["draft_ready"] is False
    assert body["missing_information"]

    desc_bn = owner.post(
        f"/api/v1/workspaces/{ws_id}/automations/describe",
        json={
            "description": "আমি আমার ওয়েবসাইটে অর্ডার নেওয়ার জন্য একটি অ্যাসিস্ট্যান্ট চাই।",
            "preferred_language": "bn",
        },
    )
    assert desc_bn.status_code == 200
    assert desc_bn.json()["matched_template"]["key"] == "order_collection"
    assert desc_bn.json()["recommended_personality"]["language"] == "bn"

    # Create draft from template
    created = owner.post(
        f"/api/v1/workspaces/{ws_id}/automations",
        json={
            "name": "Coffee Order Helper",
            "template_key": "order_collection",
            "creation_mode": "guided",
        },
    )
    assert created.status_code == 201
    auto = created.json()
    auto_id = auto["id"]
    assert auto["status"] == "draft"
    assert auto["revision"] == 1
    assert auto["is_complete_for_testing"] is False

    # Cannot mark ready_for_testing when business description / products / FAQs are missing
    premature = owner.patch(
        f"/api/v1/workspaces/{ws_id}/automations/{auto_id}",
        json={"mark_ready_for_testing": True},
    )
    assert premature.status_code == 422
    assert premature.json()["error"]["code"] == "DRAFT_INCOMPLETE"

    # Fill required business details & mark ready_for_testing
    updated = owner.patch(
        f"/api/v1/workspaces/{ws_id}/automations/{auto_id}",
        json={
            "draft_step": 6,
            "business_info": {
                "business_name": "Dhaka Roasters",
                "business_description": "Fresh roasted coffee beans delivered across Dhaka.",
                "products_services": "Espresso roast 250g, Pour-over blend 250g",
                "pricing": "650 BDT per bag",
                "faqs": "Delivery takes 24 hours inside Dhaka.",
                "website_url": "https://dhakaroasters.example.com",
            },
            "personality": {
                "tone": "friendly",
                "language": "both",
                "response_length": "balanced",
                "instructions": "Greet politely in the customer's language.",
            },
            "mark_ready_for_testing": True,
        },
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["status"] == "ready_for_testing"
    assert data["revision"] == 2
    assert data["is_complete_for_testing"] is True
    assert data["workflow_draft"]["schema_version"] == "1.0.0"
    assert any("Dhaka Roasters" in line for line in data["draft_summary"])

    # Duplicate draft starts cleanly as a new draft at revision 1
    dup = owner.post(f"/api/v1/workspaces/{ws_id}/automations/{auto_id}/duplicate")
    assert dup.status_code == 201
    dup_data = dup.json()
    assert dup_data["id"] != auto_id
    assert dup_data["name"] == "Copy of Coffee Order Helper"
    assert dup_data["status"] == "draft"
    assert dup_data["revision"] == 1

    # Delete duplicate
    deleted = owner.delete(f"/api/v1/workspaces/{ws_id}/automations/{dup_data['id']}")
    assert deleted.status_code == 200
    assert len(owner.get(f"/api/v1/workspaces/{ws_id}/automations").json()) == 1


def test_automation_tenant_isolation_and_rbac(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    owner = make_client(test_settings, db_session_factory)
    outsider = make_client(test_settings, db_session_factory)
    viewer = make_client(test_settings, db_session_factory)
    member = make_client(test_settings, db_session_factory)

    _register(owner, name="Owner", email="a-owner@example.com")
    _register(outsider, name="Outsider", email="b-outsider@example.com")
    viewer_user = _register(viewer, name="Viewer", email="a-viewer@example.com")
    member_user = _register(member, name="Member", email="a-member@example.com")

    ws = owner.post("/api/v1/workspaces", json={"name": "Alpha Shop"}).json()
    ws_id = ws["id"]
    auto = owner.post(
        f"/api/v1/workspaces/{ws_id}/automations",
        json={"name": "Alpha FAQ Bot", "template_key": "faq_assistant"},
    ).json()
    auto_id = auto["id"]

    with db_session_factory() as db:
        db.add(
            WorkspaceMember(
                workspace_id=uuid.UUID(ws_id),
                user_id=uuid.UUID(viewer_user["id"]),
                role="viewer",
            )
        )
        db.add(
            WorkspaceMember(
                workspace_id=uuid.UUID(ws_id),
                user_id=uuid.UUID(member_user["id"]),
                role="member",
            )
        )
        db.commit()

    # Outsider gets 404 everywhere
    assert outsider.get(f"/api/v1/workspaces/{ws_id}/automations").status_code == 404
    assert outsider.get(f"/api/v1/workspaces/{ws_id}/automations/{auto_id}").status_code == 404
    assert (
        outsider.patch(
            f"/api/v1/workspaces/{ws_id}/automations/{auto_id}", json={"name": "Nope"}
        ).status_code
        == 404
    )
    assert outsider.delete(f"/api/v1/workspaces/{ws_id}/automations/{auto_id}").status_code == 404

    # Viewer can read, cannot create/update/duplicate/delete
    assert viewer.get(f"/api/v1/workspaces/{ws_id}/automations").status_code == 200
    assert (
        viewer.post(
            f"/api/v1/workspaces/{ws_id}/automations",
            json={"name": "Blocked"},
        ).status_code
        == 403
    )
    assert (
        viewer.patch(
            f"/api/v1/workspaces/{ws_id}/automations/{auto_id}", json={"name": "Blocked"}
        ).status_code
        == 403
    )
    assert viewer.delete(f"/api/v1/workspaces/{ws_id}/automations/{auto_id}").status_code == 403

    # Member can create/update/duplicate, cannot delete
    assert (
        member.patch(
            f"/api/v1/workspaces/{ws_id}/automations/{auto_id}",
            json={"name": "Alpha FAQ Bot v2"},
        ).status_code
        == 200
    )
    assert member.delete(f"/api/v1/workspaces/{ws_id}/automations/{auto_id}").status_code == 403
