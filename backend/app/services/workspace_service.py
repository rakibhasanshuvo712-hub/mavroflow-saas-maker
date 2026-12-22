"""Multi-tenant workspace management service with strict membership enforcement."""

from __future__ import annotations

import re
import secrets
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import set_rls_context
from app.models.user import User
from app.models.workspace import AuditLog, Workspace, WorkspaceMember
from app.schemas.workspace import (
    ActivityListResponse,
    AuditLogResponse,
    CreateWorkspaceRequest,
    UpdateWorkspaceRequest,
    WorkspaceResponse,
)
from app.services.audit_service import record_audit_event


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not base:
        base = "workspace"
    return base[:48]


def _generate_unique_slug(db: Session, name: str) -> str:
    base = _slugify(name)
    candidate = base
    for _ in range(10):
        exists = db.scalar(select(Workspace.id).where(Workspace.slug == candidate))
        if exists is None:
            return candidate
        candidate = f"{base}-{secrets.token_hex(3)}"
    return f"{base}-{secrets.token_hex(6)}"


def _to_workspace_response(workspace: Workspace, role: str, member_count: int) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        business_category=workspace.business_category,
        description=workspace.description,
        default_language=workspace.default_language,  # type: ignore[arg-type]
        timezone=workspace.timezone,
        website_url=workspace.website_url,
        is_demo=workspace.is_demo,
        role=role,  # type: ignore[arg-type]
        member_count=member_count,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
    )


def _get_membership_and_workspace(
    db: Session, *, user: User, workspace_id: uuid.UUID
) -> tuple[Workspace, WorkspaceMember]:
    row = db.execute(
        select(Workspace, WorkspaceMember)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(Workspace.id == workspace_id, WorkspaceMember.user_id == user.id)
    ).first()
    if row is None:
        # Return 404 to avoid leaking whether another tenant's workspace exists.
        raise AppError(
            status_code=404,
            code="WORKSPACE_NOT_FOUND",
            message="We couldn't find that business workspace.",
        )
    workspace, membership = row
    set_rls_context(db, user_id=user.id, workspace_id=workspace.id)
    return workspace, membership


def list_user_workspaces(db: Session, *, user: User) -> list[WorkspaceResponse]:
    member_counts = (
        select(
            WorkspaceMember.workspace_id.label("ws_id"),
            func.count(WorkspaceMember.id).label("member_count"),
        )
        .group_by(WorkspaceMember.workspace_id)
        .subquery()
    )
    rows = db.execute(
        select(Workspace, WorkspaceMember.role, member_counts.c.member_count)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .join(member_counts, member_counts.c.ws_id == Workspace.id)
        .where(WorkspaceMember.user_id == user.id)
        .order_by(Workspace.created_at.desc())
    ).all()
    return [
        _to_workspace_response(workspace, role, int(count)) for workspace, role, count in rows
    ]


def create_workspace(
    db: Session, *, user: User, payload: CreateWorkspaceRequest
) -> WorkspaceResponse:
    workspace = Workspace(
        name=payload.name,
        slug=_generate_unique_slug(db, payload.name),
        business_category=payload.business_category,
        description=payload.description,
        default_language=payload.default_language,
        timezone=payload.timezone,
        website_url=payload.website_url,
        created_by_user_id=user.id,
    )
    db.add(workspace)
    db.flush()

    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=user.id,
        role="owner",
    )
    db.add(membership)

    record_audit_event(
        db,
        action="workspace.created",
        entity_type="workspace",
        entity_id=str(workspace.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        summary=f"Created business workspace \"{workspace.name}\"",
        metadata={
            "business_category": workspace.business_category,
            "default_language": workspace.default_language,
        },
    )
    db.commit()
    db.refresh(workspace)
    return _to_workspace_response(workspace, "owner", 1)


def get_workspace_for_user(
    db: Session, *, user: User, workspace_id: uuid.UUID
) -> WorkspaceResponse:
    workspace, membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    member_count = (
        db.scalar(
            select(func.count(WorkspaceMember.id)).where(
                WorkspaceMember.workspace_id == workspace.id
            )
        )
        or 1
    )
    return _to_workspace_response(workspace, membership.role, int(member_count))


def update_workspace(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    payload: UpdateWorkspaceRequest,
) -> WorkspaceResponse:
    workspace, membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    if membership.role not in {"owner", "admin"}:
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Only a workspace owner or admin can edit these business settings.",
        )

    changed: list[str] = []
    fields = payload.model_fields_set
    if "name" in fields and payload.name is not None and payload.name != workspace.name:
        workspace.name = payload.name
        changed.append("name")
    if "business_category" in fields and payload.business_category != workspace.business_category:
        workspace.business_category = payload.business_category
        changed.append("business_category")
    if "description" in fields and payload.description != workspace.description:
        workspace.description = payload.description
        changed.append("description")
    if (
        "default_language" in fields
        and payload.default_language is not None
        and payload.default_language != workspace.default_language
    ):
        workspace.default_language = payload.default_language
        changed.append("default_language")
    if (
        "timezone" in fields
        and payload.timezone is not None
        and payload.timezone != workspace.timezone
    ):
        workspace.timezone = payload.timezone
        changed.append("timezone")
    if "website_url" in fields and payload.website_url != workspace.website_url:
        workspace.website_url = payload.website_url
        changed.append("website_url")

    if changed:
        record_audit_event(
            db,
            action="workspace.updated",
            entity_type="workspace",
            entity_id=str(workspace.id),
            workspace_id=workspace.id,
            actor_user_id=user.id,
            summary=f"Updated workspace settings for \"{workspace.name}\"",
            metadata={"fields": changed},
        )
        db.commit()
        db.refresh(workspace)

    member_count = (
        db.scalar(
            select(func.count(WorkspaceMember.id)).where(
                WorkspaceMember.workspace_id == workspace.id
            )
        )
        or 1
    )
    return _to_workspace_response(workspace, membership.role, int(member_count))


def delete_workspace(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    confirm_name: str,
) -> str:
    workspace, membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    if membership.role != "owner":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Only the workspace owner can permanently delete a workspace.",
        )
    if confirm_name.strip() != workspace.name.strip():
        raise AppError(
            status_code=400,
            code="CONFIRMATION_MISMATCH",
            message=f"Please type \"{workspace.name}\" exactly to confirm deletion.",
        )

    deleted_name = workspace.name
    deleted_id = str(workspace.id)

    # Record outside workspace_id FK so the deletion trail remains after cascade.
    record_audit_event(
        db,
        action="workspace.deleted",
        entity_type="workspace",
        entity_id=deleted_id,
        workspace_id=None,
        actor_user_id=user.id,
        summary=f"Deleted business workspace \"{deleted_name}\"",
    )
    db.delete(workspace)
    db.commit()
    return deleted_name


def list_workspace_activity(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> ActivityListResponse:
    workspace, _membership = _get_membership_and_workspace(
        db, user=user, workspace_id=workspace_id
    )
    total = (
        db.scalar(select(func.count(AuditLog.id)).where(AuditLog.workspace_id == workspace.id))
        or 0
    )
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace.id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    items = [
        AuditLogResponse(
            id=row.id,
            workspace_id=row.workspace_id,
            actor_user_id=row.actor_user_id,
            action=row.action,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            summary=row.summary,
            metadata=row.metadata_json,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return ActivityListResponse(items=items, total=int(total), limit=limit, offset=offset)
