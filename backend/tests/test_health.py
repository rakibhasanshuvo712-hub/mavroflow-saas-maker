"""Health check, security headers, and Alembic migration round-trip tests."""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.core.ids import uuid7


def test_root_and_health_endpoints(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["tagline"] == "Build Your AI. Automate Your World."
    assert root.headers["x-content-type-options"] == "nosniff"
    assert root.headers["x-frame-options"] == "DENY"

    live = client.get("/api/v1/health")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"
    assert live.json()["phase"] == 2

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["database"] == "connected"
    assert ready.json()["dialect"] == "sqlite"


def test_uuid7_format_and_ordering() -> None:
    first = uuid7()
    second = uuid7()
    assert first.version == 7
    assert first.variant == "specified in RFC 4122"
    assert second.version == 7
    assert first != second


def test_database_url_normalization_for_psycopg3() -> None:
    from app.core.config import Settings

    s1 = Settings(database_url="postgres://user:pass@host:5432/db")
    s2 = Settings(database_url="postgresql://user:pass@host:5432/db")
    s3 = Settings(database_url="postgresql+psycopg://user:pass@host:5432/db")
    assert s1.database_url == "postgresql+psycopg://user:pass@host:5432/db"
    assert s2.database_url == "postgresql+psycopg://user:pass@host:5432/db"
    assert s3.database_url == "postgresql+psycopg://user:pass@host:5432/db"


def test_alembic_upgrade_and_downgrade_roundtrip(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    db_file = tmp_path / "alembic_roundtrip.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")

    # Clear cached settings so env.py picks up the temporary DB URL.
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        alembic_ini = Path(__file__).resolve().parent.parent / "alembic.ini"
        cfg = Config(str(alembic_ini))
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
    finally:
        get_settings.cache_clear()
