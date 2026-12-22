"""Liveness and database readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def liveness(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "phase": settings.current_phase,
        "environment": settings.environment,
    }


@router.get("/health/ready")
def readiness(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    dialect = db.get_bind().dialect.name
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "database": "connected",
            "dialect": dialect,
            "phase": settings.current_phase,
        }
    except Exception:
        response.status_code = 503
        return {
            "status": "degraded",
            "database": "unreachable",
            "dialect": dialect,
            "phase": settings.current_phase,
        }
