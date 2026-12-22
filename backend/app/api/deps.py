"""Shared FastAPI dependencies for authentication and tenant isolation."""

from __future__ import annotations

import uuid

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db, set_rls_context
from app.models.user import User


def _extract_access_token(request: Request, settings: Settings) -> str | None:
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(settings.access_cookie_name)
    return cookie_token or None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    token = _extract_access_token(request, settings)
    if not token:
        raise AppError(
            status_code=401,
            code="AUTHENTICATION_REQUIRED",
            message="Please sign in to continue.",
        )

    claims = decode_access_token(token, settings)
    try:
        user_id = uuid.UUID(str(claims["sub"]))
    except (KeyError, ValueError) as exc:
        raise AppError(
            status_code=401,
            code="INVALID_TOKEN",
            message="Please sign in again.",
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(
            status_code=401,
            code="INVALID_SESSION_USER",
            message="Please sign in again to continue.",
        )

    set_rls_context(db, user_id=user.id)
    return user


def get_optional_current_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User | None:
    try:
        return get_current_user(request, db=db, settings=settings)
    except AppError:
        return None
