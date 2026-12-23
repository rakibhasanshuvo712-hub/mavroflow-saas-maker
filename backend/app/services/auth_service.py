"""Authentication, rotating refresh sessions, and account profile management."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.ids import uuid7
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    password_needs_rehash,
    verify_password,
)
from app.db.session import set_rls_context
from app.models.user import RefreshSession, User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    UpdateProfileRequest,
)
from app.services.audit_service import record_audit_event
from app.services.workspace_service import _generate_unique_slug


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _issue_session_tokens(
    db: Session,
    *,
    user: User,
    settings: Settings,
    user_agent: str | None = None,
    family_id: uuid.UUID | None = None,
) -> tuple[str, str, int]:
    access_token, _expires_at = create_access_token(
        user_id=user.id,
        email=user.email,
        settings=settings,
    )
    raw_refresh = generate_refresh_token()
    session_row = RefreshSession(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        family_id=family_id or uuid7(),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
        user_agent=(user_agent or "")[:500] or None,
    )
    db.add(session_row)
    return access_token, raw_refresh, settings.access_token_expire_minutes * 60


def register_user(
    db: Session,
    *,
    payload: RegisterRequest,
    settings: Settings,
    user_agent: str | None = None,
) -> tuple[User, str, str, int]:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise AppError(
            status_code=409,
            code="EMAIL_TAKEN",
            message="An account with this email already exists. Try signing in instead.",
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.flush()

    access_token, raw_refresh, expires_in = _issue_session_tokens(
        db, user=user, settings=settings, user_agent=user_agent
    )
    record_audit_event(
        db,
        action="user.registered",
        entity_type="user",
        entity_id=str(user.id),
        actor_user_id=user.id,
        summary="Created MavroFlow account",
        metadata={"preferred_language": user.preferred_language},
    )

    if payload.business_name:
        # Ensure PostgreSQL FORCE RLS permits creating the initial workspace for this new user.
        set_rls_context(db, user_id=user.id)
        workspace = Workspace(
            name=payload.business_name,
            slug=_generate_unique_slug(db, payload.business_name),
            default_language=user.preferred_language,
            timezone="UTC",
            created_by_user_id=user.id,
        )
        db.add(workspace)
        db.flush()
        db.add(
            WorkspaceMember(
                workspace_id=workspace.id,
                user_id=user.id,
                role="owner",
            )
        )
        record_audit_event(
            db,
            action="workspace.created",
            entity_type="workspace",
            entity_id=str(workspace.id),
            workspace_id=workspace.id,
            actor_user_id=user.id,
            summary=f'Created business workspace "{workspace.name}" during sign-up',
            metadata={"source": "signup"},
        )

    db.commit()
    db.refresh(user)
    return user, access_token, raw_refresh, expires_in


def authenticate_user(
    db: Session,
    *,
    payload: LoginRequest,
    settings: Settings,
    user_agent: str | None = None,
) -> tuple[User, str, str, int]:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(
            status_code=401,
            code="INVALID_CREDENTIALS",
            message="That email or password doesn't match our records. Please try again.",
        )
    if not user.is_active:
        raise AppError(
            status_code=403,
            code="ACCOUNT_DISABLED",
            message="This account is currently paused. Please contact support.",
        )

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)

    access_token, raw_refresh, expires_in = _issue_session_tokens(
        db, user=user, settings=settings, user_agent=user_agent
    )
    record_audit_event(
        db,
        action="user.signed_in",
        entity_type="user",
        entity_id=str(user.id),
        actor_user_id=user.id,
        summary="Signed in to MavroFlow",
    )
    db.commit()
    db.refresh(user)
    return user, access_token, raw_refresh, expires_in


def rotate_refresh_session(
    db: Session,
    *,
    raw_refresh_token: str | None,
    settings: Settings,
    user_agent: str | None = None,
) -> tuple[User, str, str, int]:
    if not raw_refresh_token:
        raise AppError(
            status_code=401,
            code="MISSING_REFRESH_TOKEN",
            message="Please sign in again to continue.",
        )

    token_hash = hash_refresh_token(raw_refresh_token)
    session_row = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))
    if session_row is None:
        raise AppError(
            status_code=401,
            code="INVALID_REFRESH_TOKEN",
            message="Your session could not be verified. Please sign in again.",
        )

    now = datetime.now(UTC)
    if session_row.revoked_at is not None:
        # Refresh token reuse detected — revoke entire session family immediately.
        db.execute(
            update(RefreshSession)
            .where(
                RefreshSession.family_id == session_row.family_id,
                RefreshSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        raise AppError(
            status_code=401,
            code="SESSION_REVOKED",
            message="For your safety, please sign in again.",
        )

    if _as_utc(session_row.expires_at) <= now:
        session_row.revoked_at = now
        db.commit()
        raise AppError(
            status_code=401,
            code="SESSION_EXPIRED",
            message="Your session expired. Please sign in again.",
        )

    user = db.get(User, session_row.user_id)
    if user is None or not user.is_active:
        session_row.revoked_at = now
        db.commit()
        raise AppError(
            status_code=401,
            code="INVALID_SESSION_USER",
            message="Please sign in again to continue.",
        )

    session_row.revoked_at = now
    access_token, new_refresh, expires_in = _issue_session_tokens(
        db,
        user=user,
        settings=settings,
        user_agent=user_agent,
        family_id=session_row.family_id,
    )
    db.commit()
    db.refresh(user)
    return user, access_token, new_refresh, expires_in


def logout_session(
    db: Session,
    *,
    raw_refresh_token: str | None,
    actor: User | None,
) -> None:
    if raw_refresh_token:
        token_hash = hash_refresh_token(raw_refresh_token)
        session_row = db.scalar(
            select(RefreshSession).where(
                RefreshSession.token_hash == token_hash,
                RefreshSession.revoked_at.is_(None),
            )
        )
        if session_row is not None:
            session_row.revoked_at = datetime.now(UTC)

    if actor is not None:
        record_audit_event(
            db,
            action="user.signed_out",
            entity_type="user",
            entity_id=str(actor.id),
            actor_user_id=actor.id,
            summary="Signed out safely",
        )
    db.commit()


def update_user_profile(
    db: Session,
    *,
    user: User,
    payload: UpdateProfileRequest,
) -> User:
    changed: list[str] = []
    if payload.full_name is not None and payload.full_name != user.full_name:
        user.full_name = payload.full_name
        changed.append("full_name")
    if (
        payload.preferred_language is not None
        and payload.preferred_language != user.preferred_language
    ):
        user.preferred_language = payload.preferred_language
        changed.append("preferred_language")
    if payload.theme_preference is not None and payload.theme_preference != user.theme_preference:
        user.theme_preference = payload.theme_preference
        changed.append("theme_preference")

    if changed:
        record_audit_event(
            db,
            action="user.profile_updated",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=user.id,
            summary="Updated account preferences",
            metadata={"fields": changed},
        )
        db.commit()
        db.refresh(user)
    return user


def change_user_password(
    db: Session,
    *,
    user: User,
    payload: ChangePasswordRequest,
    settings: Settings,
    user_agent: str | None = None,
) -> tuple[str, str, int]:
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError(
            status_code=400,
            code="CURRENT_PASSWORD_INCORRECT",
            message="Your current password isn't right. Please try again.",
        )
    if payload.current_password == payload.new_password:
        raise AppError(
            status_code=400,
            code="PASSWORD_UNCHANGED",
            message="Please choose a different password from your current one.",
        )

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password)

    # Revoke all existing refresh sessions so other devices must sign in again.
    db.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )

    access_token, raw_refresh, expires_in = _issue_session_tokens(
        db, user=user, settings=settings, user_agent=user_agent
    )
    record_audit_event(
        db,
        action="user.password_changed",
        entity_type="user",
        entity_id=str(user.id),
        actor_user_id=user.id,
        summary="Changed account password and signed out other devices",
    )
    db.commit()
    return access_token, raw_refresh, expires_in
