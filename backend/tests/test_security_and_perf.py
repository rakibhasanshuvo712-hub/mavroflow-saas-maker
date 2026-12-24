"""SQA suite: security headers, rate limiting, gzip, caching, injection safety, secret hygiene."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.models.workspace import AuditLog


def test_security_timing_cache_and_gzip_headers(client: TestClient) -> None:
    tpl = client.get("/api/v1/templates", headers={"Accept-Encoding": "gzip"})
    assert tpl.status_code == 200
    assert tpl.headers["x-content-type-options"] == "nosniff"
    assert tpl.headers["x-frame-options"] == "DENY"
    assert tpl.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in tpl.headers["permissions-policy"]
    assert float(tpl.headers["x-process-time-ms"]) >= 0.0
    assert "public" in tpl.headers["cache-control"]
    assert tpl.headers.get("content-encoding") == "gzip"

    # Private auth endpoints must never be cached
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 401
    assert me.headers["cache-control"] == "no-store"


def test_production_emits_hsts_header(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.core.config import get_settings
    from app.main import create_app

    prod = Settings(
        environment="production",
        database_url=f"sqlite:///{(tmp_path / 'prod_hdr.db').as_posix()}",
        secret_key="prod-secret-key-with-plenty-of-random-characters-987654321",
        cookie_secure=True,
        cors_origins="https://mavroflow-frontend.vercel.app",
    )
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: prod
    # Recreate via lifespan-free app check using env override on settings instance inside middleware
    import app.main as main_mod

    orig = main_mod.get_settings
    main_mod.get_settings = lambda: prod
    try:
        prod_app = create_app()
        with TestClient(prod_app) as c:
            res = c.get("/api/v1/health")
            assert res.status_code == 200
            assert "max-age=31536000" in res.headers["strict-transport-security"]
    finally:
        main_mod.get_settings = orig


def test_auth_login_rate_limiting(client: TestClient) -> None:
    for _ in range(15):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPassword1"},
        )
        assert r.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword1"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


def test_injection_resilience_and_audit_secret_hygiene(
    client: TestClient, db_session_factory: sessionmaker[Session]
) -> None:
    secret_pw = "SuperSecretPw9988!"
    # SQLi-like payload in name & search query stays safely parameterized
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Robert'); DROP TABLE users;--",
            "email": "sqa-hygiene@example.com",
            "password": secret_pw,
            "business_name": "<script>alert(1)</script> Shop",
        },
    )
    assert reg.status_code == 201

    search = client.get("/api/v1/templates?q=' OR 1=1;--")
    assert search.status_code == 200
    assert search.json() == []

    # Invalid UUID path parameter returns clean 422 JSON envelope (never 500)
    bad_id = client.get("/api/v1/workspaces/not-a-valid-uuid")
    assert bad_id.status_code == 422
    assert bad_id.json()["error"]["code"] == "VALIDATION_ERROR"

    # Audit log must never store plaintext password or tokens
    with db_session_factory() as db:
        logs = db.scalars(select(AuditLog)).all()
        assert len(logs) >= 2
        for entry in logs:
            blob = f"{entry.summary} {entry.metadata_json}"
            assert secret_pw not in blob
            assert "password_hash" not in blob
            assert "refresh_token" not in blob
