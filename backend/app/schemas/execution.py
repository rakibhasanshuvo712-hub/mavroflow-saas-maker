"""Schemas for Phase 3 & 4 validation, versioning, execution engine, simulation, leads & orders."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

RunStatus = Literal["queued", "running", "completed", "failed", "escalated", "timed_out"]
StepStatus = Literal["ok", "retry", "failed", "skipped"]
LeadStatus = Literal["new", "contacted", "qualified", "archived"]
OrderStatus = Literal["pending", "confirmed", "cancelled", "fulfilled"]


class ValidationIssue(BaseModel):
    code: str
    severity: Literal["error", "warning"]
    message: str
    node_id: str | None = None


class ValidationCheck(BaseModel):
    key: str
    label: str
    status: Literal["pass", "warning", "fail"]
    detail: str


class WorkflowValidationResponse(BaseModel):
    valid: bool
    errors: list[ValidationIssue]
    warnings: list[ValidationIssue]
    checks: list[ValidationCheck]
    missing_items: list[str]
    can_save_version: bool
    can_live_publish: bool = False
    live_publish_note: str = (
        "You can save versions and run full sandbox tests now. "
        "Connecting live channels (Website Widget, Meta, WhatsApp, Email) arrives in Phases 5, 7–8."
    )


class CreateVersionRequest(BaseModel):
    change_summary: str = Field(
        default="Saved validated workflow version", min_length=2, max_length=240
    )


class AutomationVersionResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    automation_id: uuid.UUID
    version_number: int
    workflow_json: dict[str, Any]
    change_summary: str
    published_by_user_id: uuid.UUID | None
    is_live_published: bool
    created_at: datetime


class ExecuteRunRequest(BaseModel):
    message: str = Field(default="", max_length=2000)
    trigger_type: str | None = Field(default=None, max_length=80)
    channel: str | None = Field(default=None, max_length=40)
    customer_name: str | None = Field(default=None, max_length=120)
    customer_type: Literal["new", "returning"] = "new"
    dedupe_key: str | None = Field(default=None, max_length=160)
    conversation_state: dict[str, Any] = Field(default_factory=dict)
    is_simulation: bool = False
    order_code: str | None = Field(default=None, max_length=80)


class SimulateRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    channel: str | None = Field(default=None, max_length=40)
    customer_name: str = Field(default="Test Customer", max_length=120)
    customer_type: Literal["new", "returning"] = "new"
    conversation_state: dict[str, Any] = Field(default_factory=dict)
    order_code: str | None = Field(default=None, max_length=80)


class WorkflowStepLogResponse(BaseModel):
    id: uuid.UUID
    node_id: str
    node_type: str
    attempt: int
    status: StepStatus
    plain_explanation: str
    input_summary: dict[str, Any]
    output_summary: dict[str, Any]
    duration_ms: int
    created_at: datetime


class WorkflowRunSummaryResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    automation_id: uuid.UUID
    version_id: uuid.UUID | None
    dedupe_key: str | None
    trigger_type: str
    status: RunStatus
    step_count: int
    is_simulation: bool
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    error_summary: str | None
    started_at: datetime
    finished_at: datetime | None


class WorkflowRunDetailResponse(WorkflowRunSummaryResponse):
    step_logs: list[WorkflowStepLogResponse]


class SimulateResponse(BaseModel):
    run_id: uuid.UUID
    status: RunStatus
    reply: str
    matched_intent: str
    knowledge_hit: bool
    what_happened: str
    why_it_happened: str
    what_happens_next: str
    missing_configuration: list[str]
    conversation_state: dict[str, Any]
    step_logs: list[WorkflowStepLogResponse]
    validation: WorkflowValidationResponse
    created_lead_id: uuid.UUID | None = None
    created_order_code: str | None = None


class LeadResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    automation_id: uuid.UUID | None
    full_name: str
    email: str | None
    phone: str | None
    status: LeadStatus
    custom_fields: dict[str, Any]
    is_simulation: bool
    created_at: datetime
    updated_at: datetime


class OrderResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    automation_id: uuid.UUID | None
    order_code: str
    customer_name: str
    customer_contact: str
    line_items: list[dict[str, Any]]
    total_amount: Decimal
    currency: str
    status: OrderStatus
    is_simulation: bool
    created_at: datetime
    updated_at: datetime
