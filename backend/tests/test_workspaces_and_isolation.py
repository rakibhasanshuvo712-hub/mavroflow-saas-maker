"""Workspace CRUD, RBAC enforcement, audit log, and strict tenant isolation tests."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.models.user import User
from app.models.workspace import AuditLog, WorkspaceMember
from tests.conftest import make_client


def _register_user(client, *, name: str, email: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123",
            "preferred_language": "en",
        },
    )
    assert resp.status_code == 201
    return resp.json()["user"]


def test_workspace_crud_and_audit_activity(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    owner = make_client(test_settings, db_session_factory)
    _register_user(owner, name="Rafi Islam", email="rafi@shop.com")

    # Initially zero workspaces
    assert owner.get("/api/v1/workspaces").json() == []

    # Invalid URL & timezone return friendly 422
    bad_ws = owner.post(
        "/api/v1/workspaces",
        json={"name": "Spice House", "website_url": "ftp://nope", "timezone": "Mars/Base"},
    )
    assert bad_ws.status_code == 422

    # Create workspace
    created = owner.post(
        "/api/v1/workspaces",
        json={
            "name": "Spice House",
            "business_category": "Restaurant",
            "description": "Local Dhaka takeaway & catering.",
            "default_language": "both",
            "timezone": "Asia/Dhaka",
            "website_url": "https://spicehouse.example.com",
        },
    )
    assert created.status_code == 201
    ws = created.json()
    ws_id = ws["id"]
    assert ws["name"] == "Spice House"
    assert ws["slug"] == "spice-house"
    assert ws["role"] == "owner"
    assert ws["member_count"] == 1
    assert ws["is_demo"] is False

    # Update workspace
    updated = owner.patch(
        f"/api/v1/workspaces/{ws_id}",
        json={"name": "Spice House Kitchen", "description": "Updated hours & catering."},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Spice House Kitchen"

    # Activity feed contains real create + update logs newest first
    activity = owner.get(f"/api/v1/workspaces/{ws_id}/activity?limit=10&offset=0")
    assert activity.status_code == 200
    data = activity.json()
    assert data["total"] == 2
    assert data["items"][0]["action"] == "workspace.updated"
    assert data["items"][1]["action"] == "workspace.created"

    # Delete requires exact workspace name confirmation
    wrong_del = owner.request(
        "DELETE", f"/api/v1/workspaces/{ws_id}", json={"confirm_name": "Wrong Name"}
    )
    assert wrong_del.status_code == 400
    assert wrong_del.json()["error"]["code"] == "CONFIRMATION_MISMATCH"

    ok_del = owner.request(
        "DELETE", f"/api/v1/workspaces/{ws_id}", json={"confirm_name": "Spice House Kitchen"}
    )
    assert ok_del.status_code == 200
    assert owner.get("/api/v1/workspaces").json() == []

    # Deletion audit event survives workspace cascade
    with db_session_factory() as db:
        deleted_events = db.scalars(
            select(AuditLog).where(AuditLog.action == "workspace.deleted")
        ).all()
        assert len(deleted_events) == 1
        assert deleted_events[0].entity_id == ws_id


def test_strict_cross_tenant_isolation(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    tenant_a = make_client(test_settings, db_session_factory)
    tenant_b = make_client(test_settings, db_session_factory)

    _register_user(tenant_a, name="Owner A", email="owner-a@example.com")
    _register_user(tenant_b, name="Owner B", email="owner-b@example.com")

    ws_a = tenant_a.post("/api/v1/workspaces", json={"name": "Alpha Bakery"}).json()
    ws_b = tenant_b.post("/api/v1/workspaces", json={"name": "Beta Crafts"}).json()

    # Lists are strictly disjoint
    assert [w["id"] for w in tenant_a.get("/api/v1/workspaces").json()] == [ws_a["id"]]
    assert [w["id"] for w in tenant_b.get("/api/v1/workspaces").json()] == [ws_b["id"]]

    # Tenant B cannot read, update, delete, or read activity of Tenant A's workspace
    assert tenant_b.get(f"/api/v1/workspaces/{ws_a['id']}").status_code == 404
    assert (
        tenant_b.patch(f"/api/v1/workspaces/{ws_a['id']}", json={"name": "Hijacked"}).status_code
        == 404
    )
    assert (
        tenant_b.request(
            "DELETE", f"/api/v1/workspaces/{ws_a['id']}", json={"confirm_name": "Alpha Bakery"}
        ).status_code
        == 404
    )
    assert tenant_b.get(f"/api/v1/workspaces/{ws_a['id']}/activity").status_code == 404


def test_workspace_role_permissions(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    owner = make_client(test_settings, db_session_factory)
    admin = make_client(test_settings, db_session_factory)
    viewer = make_client(test_settings, db_session_factory)

    _register_user(owner, name="Owner", email="owner-team@example.com")
    admin_user = _register_user(admin, name="Admin", email="admin-team@example.com")
    viewer_user = _register_user(viewer, name="Viewer", email="viewer-team@example.com")

    ws = owner.post("/api/v1/workspaces", json={"name": "Studio Flow"}).json()
    ws_id = uuid.UUID(ws["id"])

    # Assign admin and viewer directly in DB (Phase 9 will add invite UI/API)
    with db_session_factory() as db:
        db.add(
            WorkspaceMember(
                workspace_id=ws_id,
                user_id=uuid.UUID(admin_user["id"]),
                role="admin",
            )
        )
        db.add(
            WorkspaceMember(
                workspace_id=ws_id,
                user_id=uuid.UUID(viewer_user["id"]),
                role="viewer",
            )
        )
        assert db.get(User, uuid.UUID(admin_user["id"])) is not None
        db.commit()

    # Viewer can read & see activity, cannot update or delete
    assert viewer.get(f"/api/v1/workspaces/{ws_id}").status_code == 200
    assert viewer.get(f"/api/v1/workspaces/{ws_id}").json()["member_count"] == 3
    assert viewer.get(f"/api/v1/workspaces/{ws_id}/activity").status_code == 200
    assert (
        viewer.patch(f"/api/v1/workspaces/{ws_id}", json={"name": "No"}).status_code == 403
    )
    assert (
        viewer.request(
            "DELETE", f"/api/v1/workspaces/{ws_id}", json={"confirm_name": "Studio Flow"}
        ).status_code
        == 403
    )

    # Admin can update, cannot delete
    admin_edit = admin.patch(
        f"/api/v1/workspaces/{ws_id}", json={"description": "Admin edit"}
    )
    assert admin_edit.status_code == 200
    assert (
        admin.request(
            "DELETE", f"/api/v1/workspaces/{ws_id}", json={"confirm_name": "Studio Flow"}
        ).status_code
        == 403
    )

    # Owner can delete
    assert (
        owner.request(
            "DELETE", f"/api/v1/workspaces/{ws_id}", json={"confirm_name": "Studio Flow"}
        ).status_code
        == 200
    )
