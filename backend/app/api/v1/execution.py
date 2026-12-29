"""Phase 3 & 4 endpoints: validation, versions, pause/resume, runs, simulation, leads & orders."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.automation import AutomationResponse
from app.schemas.execution import (
    AutomationVersionResponse,
    CreateVersionRequest,
    ExecuteRunRequest,
    LeadResponse,
    OrderResponse,
    SimulateRequest,
    SimulateResponse,
    WorkflowRunDetailResponse,
    WorkflowRunSummaryResponse,
    WorkflowValidationResponse,
)
from app.services import automation_service, execution_service

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["execution"])


@router.post(
    "/automations/{automation_id}/validate",
    response_model=WorkflowValidationResponse,
)
def validate_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkflowValidationResponse:
    return execution_service.validate_automation(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id
    )


@router.post(
    "/automations/{automation_id}/versions",
    response_model=AutomationVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_version(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: CreateVersionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationVersionResponse:
    return execution_service.create_version_snapshot(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        payload=payload,
    )


@router.get(
    "/automations/{automation_id}/versions",
    response_model=list[AutomationVersionResponse],
)
def list_versions(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AutomationVersionResponse]:
    return execution_service.list_versions(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id
    )


@router.post("/automations/{automation_id}/pause", response_model=AutomationResponse)
def pause_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    row = execution_service.set_automation_paused(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id, paused=True
    )
    return automation_service._to_response(row)


@router.post("/automations/{automation_id}/resume", response_model=AutomationResponse)
def resume_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutomationResponse:
    row = execution_service.set_automation_paused(
        db, user=current_user, workspace_id=workspace_id, automation_id=automation_id, paused=False
    )
    return automation_service._to_response(row)


@router.post(
    "/automations/{automation_id}/runs",
    response_model=WorkflowRunDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def execute_run(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: ExecuteRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkflowRunDetailResponse:
    return execution_service.execute_run(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        payload=payload,
    )


@router.get(
    "/automations/{automation_id}/runs",
    response_model=list[WorkflowRunSummaryResponse],
)
def list_runs(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WorkflowRunSummaryResponse]:
    return execution_service.list_runs(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        limit=limit,
    )


@router.get(
    "/automations/{automation_id}/runs/{run_id}",
    response_model=WorkflowRunDetailResponse,
)
def get_run(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkflowRunDetailResponse:
    return execution_service.get_run_detail(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        run_id=run_id,
    )


@router.post(
    "/automations/{automation_id}/simulate",
    response_model=SimulateResponse,
)
def simulate_automation(
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: SimulateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulateResponse:
    return execution_service.simulate_automation(
        db,
        user=current_user,
        workspace_id=workspace_id,
        automation_id=automation_id,
        payload=payload,
    )


@router.get("/leads", response_model=list[LeadResponse])
def list_leads(
    workspace_id: uuid.UUID,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[LeadResponse]:
    return execution_service.list_workspace_leads(
        db, user=current_user, workspace_id=workspace_id, limit=limit
    )


@router.get("/orders", response_model=list[OrderResponse])
def list_orders(
    workspace_id: uuid.UUID,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[OrderResponse]:
    return execution_service.list_workspace_orders(
        db, user=current_user, workspace_id=workspace_id, limit=limit
    )
