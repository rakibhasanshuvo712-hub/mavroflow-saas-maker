"""Phase 3 & 4 service layer: validation, versioning, runs, simulation, leads & orders."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.automation import Automation
from app.models.execution import (
    AutomationVersion,
    Lead,
    Order,
    WorkflowRun,
    WorkflowStepLog,
)
from app.models.user import User
from app.schemas.automation import BusinessInfoSchema, CapabilityKey, ChannelKey, PersonalitySchema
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
    WorkflowStepLogResponse,
    WorkflowValidationResponse,
)
from app.services.audit_service import record_audit_event
from app.services.automation_service import _get_automation_row
from app.services.execution_engine import (
    DEFAULT_RUNNER,
    ExecutionContext,
    RunnerAdapter,
)
from app.services.workflow_validator import validate_workflow
from app.services.workspace_service import _get_membership_and_workspace


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _to_version_response(row: AutomationVersion) -> AutomationVersionResponse:
    return AutomationVersionResponse(
        id=row.id,
        workspace_id=row.workspace_id,
        automation_id=row.automation_id,
        version_number=row.version_number,
        workflow_json=dict(row.workflow_json or {}),
        change_summary=row.change_summary,
        published_by_user_id=row.published_by_user_id,
        is_live_published=row.is_live_published,
        created_at=row.created_at,
    )


def _to_step_log_response(row: WorkflowStepLog) -> WorkflowStepLogResponse:
    return WorkflowStepLogResponse(
        id=row.id,
        node_id=row.node_id,
        node_type=row.node_type,
        attempt=row.attempt,
        status=row.status,  # type: ignore[arg-type]
        plain_explanation=row.plain_explanation,
        input_summary=dict(row.input_summary or {}),
        output_summary=dict(row.output_summary or {}),
        duration_ms=row.duration_ms,
        created_at=row.created_at,
    )


def _to_run_summary(row: WorkflowRun) -> WorkflowRunSummaryResponse:
    return WorkflowRunSummaryResponse(
        id=row.id,
        workspace_id=row.workspace_id,
        automation_id=row.automation_id,
        version_id=row.version_id,
        dedupe_key=row.dedupe_key,
        trigger_type=row.trigger_type,
        status=row.status,  # type: ignore[arg-type]
        step_count=row.step_count,
        is_simulation=row.is_simulation,
        input_payload=dict(row.input_payload or {}),
        output_payload=dict(row.output_payload or {}),
        error_summary=row.error_summary,
        started_at=row.started_at,
        finished_at=row.finished_at,
    )


def _to_run_detail(db: Session, row: WorkflowRun) -> WorkflowRunDetailResponse:
    logs = db.scalars(
        select(WorkflowStepLog)
        .where(
            WorkflowStepLog.run_id == row.id,
            WorkflowStepLog.workspace_id == row.workspace_id,
        )
        .order_by(WorkflowStepLog.created_at.asc(), WorkflowStepLog.id.asc())
    ).all()
    summary = _to_run_summary(row)
    return WorkflowRunDetailResponse(
        **summary.model_dump(),
        step_logs=[_to_step_log_response(log) for log in logs],
    )


def _validate_automation_row(row: Automation) -> WorkflowValidationResponse:
    channels: list[ChannelKey] = list(row.channels or [])
    capabilities: list[CapabilityKey] = list(row.capabilities or [])
    business_info = BusinessInfoSchema.model_validate(row.business_info or {})
    return validate_workflow(
        dict(row.workflow_draft or {}),
        business_info=business_info,
        channels=channels,
        capabilities=capabilities,
    )


def validate_automation(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> WorkflowValidationResponse:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    return _validate_automation_row(row)


def create_version_snapshot(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: CreateVersionRequest,
) -> AutomationVersionResponse:
    row, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers cannot save workflow versions.",
        )

    validation = _validate_automation_row(row)
    if not validation.can_save_version:
        reasons = [e.message for e in validation.errors] + validation.missing_items
        raise AppError(
            status_code=422,
            code="WORKFLOW_INVALID",
            message="Please fix the items below before saving a validated version.",
            details=[{"field": "workflow", "message": r} for r in reasons[:6]],
        )

    max_ver = db.scalar(
        select(func.max(AutomationVersion.version_number)).where(
            AutomationVersion.automation_id == row.id,
            AutomationVersion.workspace_id == row.workspace_id,
        )
    )
    next_ver = int(max_ver or 0) + 1
    snapshot = dict(row.workflow_draft or {})
    snapshot["version"] = next_ver

    version = AutomationVersion(
        workspace_id=row.workspace_id,
        automation_id=row.id,
        version_number=next_ver,
        workflow_json=snapshot,
        change_summary=payload.change_summary.strip(),
        published_by_user_id=user.id,
        # Honest guarantee: real channel publishing arrives in Phases 5, 7-8
        is_live_published=False,
    )
    db.add(version)
    db.flush()

    row.active_version_id = version.id
    if row.status == "draft":
        row.status = "ready_for_testing"

    record_audit_event(
        db,
        action="automation.version_saved",
        entity_type="automation_version",
        entity_id=str(version.id),
        workspace_id=row.workspace_id,
        actor_user_id=user.id,
        summary=f'Saved validated version v{next_ver} for "{row.name}"',
        metadata={"automation_id": str(row.id), "version_number": next_ver},
    )
    db.commit()
    db.refresh(version)
    return _to_version_response(version)


def list_versions(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> list[AutomationVersionResponse]:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    versions = db.scalars(
        select(AutomationVersion)
        .where(
            AutomationVersion.automation_id == row.id,
            AutomationVersion.workspace_id == row.workspace_id,
        )
        .order_by(AutomationVersion.version_number.desc())
    ).all()
    return [_to_version_response(v) for v in versions]


def set_automation_paused(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    paused: bool,
) -> Automation:
    row, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers cannot pause or resume automations.",
        )
    if row.active_version_id is None and paused:
        raise AppError(
            status_code=400,
            code="NO_ACTIVE_VERSION",
            message="Save a validated version first before pausing this automation.",
        )

    row.status = "paused" if paused else "ready_for_testing"
    record_audit_event(
        db,
        action="automation.paused" if paused else "automation.resumed",
        entity_type="automation",
        entity_id=str(row.id),
        workspace_id=row.workspace_id,
        actor_user_id=user.id,
        summary=f'{"Paused" if paused else "Resumed"} "{row.name}"',
    )
    db.commit()
    db.refresh(row)
    return row


def _execute_and_persist(
    db: Session,
    *,
    row: Automation,
    workflow_dict: dict[str, object],
    version_id: uuid.UUID | None,
    message: str,
    channel: str,
    trigger_type: str,
    customer_name: str,
    customer_type: str,
    conversation_state: dict[str, object],
    dedupe_key: str | None,
    is_simulation: bool,
    order_code: str | None,
    runner: RunnerAdapter = DEFAULT_RUNNER,
) -> tuple[WorkflowRun, list[WorkflowStepLog], Lead | None, Order | None, object]:
    # Idempotency check (tenant-scoped dedupe_key)
    if dedupe_key:
        existing = db.scalar(
            select(WorkflowRun).where(
                WorkflowRun.workspace_id == row.workspace_id,
                WorkflowRun.dedupe_key == dedupe_key,
            )
        )
        if existing is not None:
            logs = list(
                db.scalars(
                    select(WorkflowStepLog)
                    .where(
                        WorkflowStepLog.run_id == existing.id,
                        WorkflowStepLog.workspace_id == row.workspace_id,
                    )
                    .order_by(WorkflowStepLog.created_at.asc(), WorkflowStepLog.id.asc())
                ).all()
            )
            return existing, logs, None, None, None

    business_info = BusinessInfoSchema.model_validate(row.business_info or {})
    personality = PersonalitySchema.model_validate(row.personality or {})

    def _lookup_order_status(code: str) -> str | None:
        order = db.scalar(
            select(Order).where(
                Order.workspace_id == row.workspace_id,
                Order.order_code == code.strip().upper(),
            )
        )
        return order.status if order else None

    ctx = ExecutionContext(
        workflow=workflow_dict,
        business_info=business_info,
        personality=personality,
        message=message,
        channel=channel,
        trigger_type=trigger_type,
        customer_name=customer_name,
        customer_type=customer_type,
        conversation_state=dict(conversation_state),
        is_simulation=is_simulation,
        order_code_lookup=order_code,
        order_status_lookup=_lookup_order_status,
    )
    result = runner.execute(ctx)

    started_at = _utcnow()
    run = WorkflowRun(
        workspace_id=row.workspace_id,
        automation_id=row.id,
        version_id=version_id,
        dedupe_key=dedupe_key,
        trigger_type=trigger_type,
        status=result.status,
        step_count=result.step_count,
        is_simulation=is_simulation,
        input_payload={
            "message": message[:1000],
            "channel": channel,
            "customer_name": customer_name,
            "customer_type": customer_type,
        },
        output_payload={
            "reply": result.reply,
            "matched_intent": result.matched_intent,
            "knowledge_hit": result.knowledge_hit,
            "what_happened": result.what_happened,
            "why_it_happened": result.why_it_happened,
            "what_happens_next": result.what_happens_next,
        },
        error_summary=result.error_summary,
        started_at=started_at,
        finished_at=_utcnow(),
    )
    db.add(run)
    db.flush()

    created_logs: list[WorkflowStepLog] = []
    for trace in result.step_logs:
        log_row = WorkflowStepLog(
            workspace_id=row.workspace_id,
            run_id=run.id,
            node_id=trace.node_id,
            node_type=trace.node_type,
            attempt=trace.attempt,
            status=trace.status,
            plain_explanation=trace.plain_explanation,
            input_summary=trace.input_summary,
            output_summary=trace.output_summary,
            duration_ms=trace.duration_ms,
        )
        db.add(log_row)
        created_logs.append(log_row)

    created_lead: Lead | None = None
    if result.lead_capture is not None:
        created_lead = Lead(
            workspace_id=row.workspace_id,
            automation_id=row.id,
            full_name=str(result.lead_capture.get("full_name") or customer_name),
            email=result.lead_capture.get("email"),
            phone=result.lead_capture.get("phone"),
            status="new",
            custom_fields=dict(result.lead_capture.get("custom_fields") or {}),
            is_simulation=is_simulation,
        )
        db.add(created_lead)

    created_order: Order | None = None
    if result.order_capture is not None:
        created_order = Order(
            workspace_id=row.workspace_id,
            automation_id=row.id,
            order_code=str(result.order_capture["order_code"]),
            customer_name=str(result.order_capture.get("customer_name") or customer_name),
            customer_contact=str(result.order_capture.get("customer_contact") or ""),
            line_items=list(result.order_capture.get("line_items") or []),
            total_amount=result.order_capture["total_amount"],
            currency=str(result.order_capture.get("currency") or "BDT"),
            status="pending",
            is_simulation=is_simulation,
        )
        db.add(created_order)

    db.flush()
    return run, created_logs, created_lead, created_order, result


def execute_run(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: ExecuteRunRequest,
) -> WorkflowRunDetailResponse:
    row, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers cannot execute automation runs.",
        )
    if row.status == "paused" and not payload.is_simulation:
        raise AppError(
            status_code=409,
            code="AUTOMATION_PAUSED",
            message="This automation is paused. Resume it before running live executions.",
        )

    workflow_dict = dict(row.workflow_draft or {})
    version_id: uuid.UUID | None = None
    if row.active_version_id is not None:
        active_ver = db.get(AutomationVersion, row.active_version_id)
        if active_ver and active_ver.workspace_id == row.workspace_id:
            workflow_dict = dict(active_ver.workflow_json or {})
            version_id = active_ver.id

    channel = payload.channel or (row.channels[0] if row.channels else "website")
    trigger_type = payload.trigger_type or "trigger.incoming_message"
    run, logs, _lead, _order, result = _execute_and_persist(
        db,
        row=row,
        workflow_dict=workflow_dict,
        version_id=version_id,
        message=payload.message,
        channel=channel,
        trigger_type=trigger_type,
        customer_name=payload.customer_name or "Guest visitor",
        customer_type=payload.customer_type,
        conversation_state=payload.conversation_state,
        dedupe_key=payload.dedupe_key,
        is_simulation=payload.is_simulation,
        order_code=payload.order_code,
    )
    if result is not None:
        record_audit_event(
            db,
            action="workflow.run_executed",
            entity_type="workflow_run",
            entity_id=str(run.id),
            workspace_id=row.workspace_id,
            actor_user_id=user.id,
            summary=f'Ran "{row.name}" ({run.status}, {run.step_count} steps)',
            metadata={"is_simulation": run.is_simulation, "automation_id": str(row.id)},
        )
    db.commit()
    db.refresh(run)
    summary = _to_run_summary(run)
    return WorkflowRunDetailResponse(
        **summary.model_dump(),
        step_logs=[_to_step_log_response(log) for log in logs],
    )


def simulate_automation(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: SimulateRequest,
) -> SimulateResponse:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    validation = _validate_automation_row(row)
    channel = payload.channel or (row.channels[0] if row.channels else "website")
    workflow_dict = dict(row.workflow_draft or {})
    nodes = list(workflow_dict.get("nodes") or [])
    entry_type = next(
        (str(n.get("type")) for n in nodes if n.get("id") == workflow_dict.get("entry_node_id")),
        "trigger.incoming_message",
    )

    run, logs, lead, order, result = _execute_and_persist(
        db,
        row=row,
        workflow_dict=workflow_dict,
        version_id=row.active_version_id,
        message=payload.message,
        channel=channel,
        trigger_type=entry_type,
        customer_name=payload.customer_name,
        customer_type=payload.customer_type,
        conversation_state=payload.conversation_state,
        dedupe_key=None,
        is_simulation=True,
        order_code=payload.order_code,
    )
    assert result is not None
    db.commit()

    return SimulateResponse(
        run_id=run.id,
        status=run.status,  # type: ignore[arg-type]
        reply=result.reply,
        matched_intent=result.matched_intent,
        knowledge_hit=result.knowledge_hit,
        what_happened=result.what_happened,
        why_it_happened=result.why_it_happened,
        what_happens_next=result.what_happens_next,
        missing_configuration=list(
            dict.fromkeys(result.missing_configuration + validation.missing_items)
        ),
        conversation_state=result.conversation_state,
        step_logs=[_to_step_log_response(log) for log in logs],
        validation=validation,
        created_lead_id=lead.id if lead else None,
        created_order_code=order.order_code if order else None,
    )


def list_runs(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    limit: int = 20,
) -> list[WorkflowRunSummaryResponse]:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    safe_limit = min(max(limit, 1), 100)
    runs = db.scalars(
        select(WorkflowRun)
        .where(
            WorkflowRun.automation_id == row.id,
            WorkflowRun.workspace_id == row.workspace_id,
        )
        .order_by(WorkflowRun.started_at.desc())
        .limit(safe_limit)
    ).all()
    return [_to_run_summary(r) for r in runs]


def get_run_detail(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    run_id: uuid.UUID,
) -> WorkflowRunDetailResponse:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    run = db.scalar(
        select(WorkflowRun).where(
            WorkflowRun.id == run_id,
            WorkflowRun.automation_id == row.id,
            WorkflowRun.workspace_id == row.workspace_id,
        )
    )
    if run is None:
        raise AppError(
            status_code=404,
            code="RUN_NOT_FOUND",
            message="We couldn't find that execution run in this workspace.",
        )
    return _to_run_detail(db, run)


def list_workspace_leads(
    db: Session, *, user: User, workspace_id: uuid.UUID, limit: int = 30
) -> list[LeadResponse]:
    workspace, _membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    rows = db.scalars(
        select(Lead)
        .where(Lead.workspace_id == workspace.id)
        .order_by(Lead.created_at.desc())
        .limit(min(max(limit, 1), 100))
    ).all()
    return [
        LeadResponse(
            id=r.id,
            workspace_id=r.workspace_id,
            automation_id=r.automation_id,
            full_name=r.full_name,
            email=r.email,
            phone=r.phone,
            status=r.status,  # type: ignore[arg-type]
            custom_fields=dict(r.custom_fields or {}),
            is_simulation=r.is_simulation,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


def list_workspace_orders(
    db: Session, *, user: User, workspace_id: uuid.UUID, limit: int = 30
) -> list[OrderResponse]:
    workspace, _membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    rows = db.scalars(
        select(Order)
        .where(Order.workspace_id == workspace.id)
        .order_by(Order.created_at.desc())
        .limit(min(max(limit, 1), 100))
    ).all()
    return [
        OrderResponse(
            id=r.id,
            workspace_id=r.workspace_id,
            automation_id=r.automation_id,
            order_code=r.order_code,
            customer_name=r.customer_name,
            customer_contact=r.customer_contact,
            line_items=list(r.line_items or []),
            total_amount=r.total_amount,
            currency=r.currency,
            status=r.status,  # type: ignore[arg-type]
            is_simulation=r.is_simulation,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]
