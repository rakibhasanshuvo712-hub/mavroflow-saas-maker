"""Multi-tenant workspace CRUD and activity endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.workspace import (
    ActivityListResponse,
    CreateWorkspaceRequest,
    DeleteWorkspaceRequest,
    UpdateWorkspaceRequest,
    WorkspaceResponse,
)
from app.services import workspace_service

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WorkspaceResponse]:
    return workspace_service.list_user_workspaces(db, user=current_user)


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: CreateWorkspaceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkspaceResponse:
    return workspace_service.create_workspace(db, user=current_user, payload=payload)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkspaceResponse:
    return workspace_service.get_workspace_for_user(
        db, user=current_user, workspace_id=workspace_id
    )


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: uuid.UUID,
    payload: UpdateWorkspaceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkspaceResponse:
    return workspace_service.update_workspace(
        db, user=current_user, workspace_id=workspace_id, payload=payload
    )


@router.delete("/{workspace_id}", response_model=MessageResponse)
def delete_workspace(
    workspace_id: uuid.UUID,
    payload: DeleteWorkspaceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    deleted_name = workspace_service.delete_workspace(
        db,
        user=current_user,
        workspace_id=workspace_id,
        confirm_name=payload.confirm_name,
    )
    return MessageResponse(message=f'Workspace "{deleted_name}" was permanently deleted.')


@router.get("/{workspace_id}/activity", response_model=ActivityListResponse)
def list_workspace_activity(
    workspace_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActivityListResponse:
    return workspace_service.list_workspace_activity(
        db, user=current_user, workspace_id=workspace_id, limit=limit, offset=offset
    )
