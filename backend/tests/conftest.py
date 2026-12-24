"""Pytest fixtures providing isolated app/database instances for every test."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import build_engine, get_db
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_rate_limit_buckets() -> None:
    from app.core.rate_limit import reset_rate_limits

    reset_rate_limits()


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_mavroflow.db"
    return Settings(
        environment="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        secret_key="test-only-secret-key-with-more-than-thirty-two-chars-abc123",
        access_token_expire_minutes=15,
        refresh_token_expire_days=7,
        cors_origins="http://localhost:3000",
        cookie_secure=False,
        auto_create_tables=False,
    )


@pytest.fixture()
def db_session_factory(test_settings: Settings) -> Generator[sessionmaker[Session], None, None]:
    engine = build_engine(test_settings.database_url)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture()
def client(
    test_settings: Settings, db_session_factory: sessionmaker[Session]
) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client


def make_client(test_settings: Settings, db_session_factory: sessionmaker[Session]) -> TestClient:
    """Create an independent TestClient with its own cookie jar sharing the test DB."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)
