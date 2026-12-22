"""Workspace-scoped automation drafts & Mode B describe endpoints (Phase 2)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.automation import (
    AutomationResponse,
    CreateAutomationRequest,
    DescribeAutomationRequest,
    DescribeAutomationResponse,
    UpdateAutomationRequest,
)
from app.schemas.common import MessageResponse
from app.services import automation_service

router = APIRouter(prefix="/workspaces/{workspace_id}/automations", tags=["automations"])


@router.get("", response_model=list[AutomationResponse])
def list_automations(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AutomationResponse]:
    return automation_service.list_workspace_automations(
        db, user=current_user, workspace_id=workspace_id
    )


@router.post("", response_model=AutomationResponse, status_code=status.HTTP_201_CREATED)
def create_automation(
    workspace_id: uuid.UUID,
    payload: CreateAutomationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    return automation_service.create_automation(
        db, user=current_user, workspace_id=workspace_id, payload=payload
    )


@router.post("/describe", response_model=DescribeAutomationResponse)
def describe_automation(
    workspace_id: uuid.UUID,
    payload: DescribeAutomationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DescribeAutomationResponse:
    return automation_service.describe_automation_draft(
        db, user=current_user, workspace_id=workspace_id, payload=payload
    )


@router.get("/{automation_id}", response_model=AutomationResponse)
def get_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    return automation_service.get_automation(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id
    )


@router.patch("/{automation_id}", response_model=AutomationResponse)
def update_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: UpdateAutomationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    return automation_service.update_automation(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        payload=payload,
    )


@router.post(
    "/{automation_id}/duplicate",
    response_model=AutomationResponse,
    status_code=status.HTTP_201_CREATED,
)
def duplicate_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    return automation_service.duplicate_automation(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id
    )


@router.delete("/{automation_id}", response_model=MessageResponse)
def delete_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    deleted_name = automation_service.delete_automation(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id
    )
    return MessageResponse(message=f'Automation draft "{deleted_name}" was deleted.')
