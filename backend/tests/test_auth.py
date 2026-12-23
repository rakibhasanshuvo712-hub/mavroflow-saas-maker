"""Authentication, refresh rotation, logout revocation, and profile tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from tests.conftest import make_client


def _register(
    client: TestClient,
    *,
    full_name: str = "Amina Rahman",
    email: str = "amina@example.com",
    password: str = "SafePass123",
    preferred_language: str = "both",
):
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "preferred_language": preferred_language,
        },
    )


def test_register_login_me_and_duplicate_email(client: TestClient) -> None:
    resp = _register(client, email="  AMINA@Example.COM  ")
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["email"] == "amina@example.com"
    assert body["user"]["preferred_language"] == "both"
    assert "password_hash" not in body["user"]
    assert body["access_token"]

    # Cookie auth works immediately on /auth/me
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "amina@example.com"

    # Bearer auth also works
    bearer_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert bearer_me.status_code == 200

    # Duplicate email returns clean 409 error envelope
    dup = _register(client, email="amina@example.com")
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_TAKEN"

    # Wrong password rejected with generic 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "amina@example.com", "password": "WrongPassword9"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_weak_password_validation_error_is_friendly(client: TestClient) -> None:
    resp = _register(client, password="short")
    assert resp.status_code == 422
    error = resp.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert "8 characters" in error["message"]


def test_unauthenticated_me_returns_401(client: TestClient) -> None:
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_refresh_rotation_and_reuse_detection(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    client = make_client(test_settings, db_session_factory)
    reg = _register(client)
    assert reg.status_code == 201
    old_refresh = client.cookies.get(test_settings.refresh_cookie_name)
    assert old_refresh

    # Rotate refresh token once
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    new_refresh = client.cookies.get(test_settings.refresh_cookie_name)
    assert new_refresh
    assert new_refresh != old_refresh

    # Replay the old refresh token in another client to simulate theft
    attacker = make_client(test_settings, db_session_factory)
    attacker.cookies.set(
        test_settings.refresh_cookie_name,
        old_refresh,
        path=f"{test_settings.api_prefix}/auth",
    )
    replay = attacker.post("/api/v1/auth/refresh")
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "SESSION_REVOKED"

    # Entire token family must now be revoked — even the victim's latest cookie fails
    victim_after = client.post("/api/v1/auth/refresh")
    assert victim_after.status_code == 401


def test_logout_revokes_session(client: TestClient, test_settings: Settings) -> None:
    _register(client)
    old_refresh = client.cookies.get(test_settings.refresh_cookie_name)
    assert old_refresh

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200

    # Refresh fails even if client re-sends the old token
    client.cookies.set(
        test_settings.refresh_cookie_name,
        old_refresh,
        path=f"{test_settings.api_prefix}/auth",
    )
    after = client.post("/api/v1/auth/refresh")
    assert after.status_code == 401


def test_profile_update_and_change_password_revokes_other_device(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> None:
    device_a = make_client(test_settings, db_session_factory)
    device_b = make_client(test_settings, db_session_factory)

    assert _register(device_a).status_code == 201
    login_b = device_b.post(
        "/api/v1/auth/login",
        json={"email": "amina@example.com", "password": "SafePass123"},
    )
    assert login_b.status_code == 200

    # Update profile
    patch = device_a.patch(
        "/api/v1/auth/me",
        json={
            "full_name": "Amina R.",
            "preferred_language": "bn",
            "theme_preference": "dark",
        },
    )
    assert patch.status_code == 200
    assert patch.json()["full_name"] == "Amina R."
    assert patch.json()["preferred_language"] == "bn"
    assert patch.json()["theme_preference"] == "dark"

    # Reject bad current password
    bad_pw = device_a.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Wrong1234", "new_password": "NewSafePass456"},
    )
    assert bad_pw.status_code == 400
    assert bad_pw.json()["error"]["code"] == "CURRENT_PASSWORD_INCORRECT"

    # Reject identical password
    same_pw = device_a.post(
        "/api/v1/auth/change-password",
        json={"current_password": "SafePass123", "new_password": "SafePass123"},
    )
    assert same_pw.status_code == 400

    # Change password succeeds, device A stays active, device B refresh is revoked
    ok_pw = device_a.post(
        "/api/v1/auth/change-password",
        json={"current_password": "SafePass123", "new_password": "NewSafePass456"},
    )
    assert ok_pw.status_code == 200
    assert device_a.post("/api/v1/auth/refresh").status_code == 200
    assert device_b.post("/api/v1/auth/refresh").status_code == 401


def test_register_with_optional_business_name_creates_workspace(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Salma Khatun",
            "email": "salma-ws@example.com",
            "password": "SafePassword123",
            "preferred_language": "both",
            "business_name": "  Sunny Leaf Bakery  ",
        },
    )
    assert res.status_code == 201
    ws_list = client.get("/api/v1/workspaces").json()
    assert len(ws_list) == 1
    assert ws_list[0]["name"] == "Sunny Leaf Bakery"
    assert ws_list[0]["role"] == "owner"
    assert ws_list[0]["default_language"] == "both"

    # Invalid 1-char business name returns friendly 422
    bad = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Short Biz",
            "email": "short-biz@example.com",
            "password": "SafePassword123",
            "business_name": "A",
        },
    )
    assert bad.status_code == 422


def test_production_rejects_dev_secret_and_insecure_cookie() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            secret_key="dev-only-change-me-mavroflow-secret-key-at-least-32-chars",
            cookie_secure=True,
        )
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            secret_key="x" * 48,
            cookie_secure=False,
        )
