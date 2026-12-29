"""Phase 2 automation draft CRUD, plain-language summary, and Mode B template/rule matcher."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.automation import Automation
from app.models.user import User
from app.schemas.auth import LanguageCode
from app.schemas.automation import (
    AutomationResponse,
    BusinessInfoSchema,
    CapabilityKey,
    ChannelKey,
    CreateAutomationRequest,
    DescribeAutomationRequest,
    DescribeAutomationResponse,
    GoalKey,
    PersonalitySchema,
    TemplateSummary,
    UpdateAutomationRequest,
)
from app.services.audit_service import record_audit_event
from app.services.template_catalog import (
    CAPABILITY_LABELS,
    build_default_workflow_dict,
    get_template,
)
from app.services.workspace_service import _get_membership_and_workspace

_CHANNEL_WORDS: dict[ChannelKey, str] = {
    "website": "your website",
    "messenger": "Facebook Messenger",
    "instagram": "Instagram",
    "whatsapp": "WhatsApp",
    "email": "Email",
}


def build_plain_summary(
    *,
    channels: list[ChannelKey],
    capabilities: list[CapabilityKey],
    business_info: BusinessInfoSchema,
    personality: PersonalitySchema,
) -> list[str]:
    channel_text = (
        ", ".join(_CHANNEL_WORDS[ch] for ch in channels) if channels else "your chosen channel"
    )
    steps: list[str] = [f"When someone contacts you on {channel_text}, your assistant receives it."]

    if business_info.business_name.strip():
        steps.append(
            f"It checks your business information for {business_info.business_name.strip()}."
        )
    else:
        steps.append("It checks your business information and FAQs (still to be added).")

    for cap in capabilities:
        if cap == "answer_questions":
            steps.append("It answers common customer questions clearly.")
        elif cap == "explain_products":
            steps.append("It explains your products or services in plain language.")
        elif cap == "recommend_products":
            steps.append("It recommends suitable options based on what the customer asks.")
        elif cap == "collect_customer_details":
            steps.append("It politely asks for customer contact details when helpful.")
        elif cap == "create_orders":
            steps.append("If the customer wants to order, it collects and confirms order details.")
        elif cap == "capture_leads":
            steps.append("It saves interested visitors as new leads for follow-up.")
        elif cap == "check_order_status":
            steps.append("It checks the status of an existing order when asked.")

    if "escalate_complaints" in capabilities:
        steps.append("If a customer shares a complaint, it apologizes politely and escalates.")
    if "notify_human" in capabilities:
        steps.append("If it cannot help with certainty, it notifies you or your team.")

    lang_note = {
        "en": "English",
        "bn": "Bangla (বাংলা)",
        "both": "English and Bangla",
    }[personality.language]
    steps.append(
        f"It replies in a {personality.tone}, {personality.response_length} "
        f"style using {lang_note}."
    )
    return steps


def validate_draft_completeness(
    *,
    channels: list[ChannelKey],
    business_info: BusinessInfoSchema,
    capabilities: list[CapabilityKey],
) -> list[str]:
    missing: list[str] = []
    if not channels:
        missing.append("Choose at least one channel where this automation should work.")
    if not business_info.business_name.strip():
        missing.append("Add your business name in Step 3.")
    if not (
        business_info.business_description.strip()
        or business_info.products_services.strip()
        or business_info.faqs.strip()
    ):
        missing.append("Add at least a short description, product/service list, or FAQ in Step 3.")
    if not capabilities:
        missing.append("Choose at least one capability your assistant can perform in Step 4.")
    return missing


def _to_response(row: Automation) -> AutomationResponse:
    channels: list[ChannelKey] = list(row.channels or [])
    capabilities: list[CapabilityKey] = list(row.capabilities or [])
    business_info = BusinessInfoSchema.model_validate(row.business_info or {})
    personality = PersonalitySchema.model_validate(row.personality or {})
    missing = validate_draft_completeness(
        channels=channels,
        business_info=business_info,
        capabilities=capabilities,
    )
    return AutomationResponse(
        id=row.id,
        workspace_id=row.workspace_id,
        name=row.name,
        description=row.description,
        template_key=row.template_key,
        goal=row.goal,  # type: ignore[arg-type]
        mode=row.mode,  # type: ignore[arg-type]
        status=row.status,  # type: ignore[arg-type]
        creation_mode=row.creation_mode,  # type: ignore[arg-type]
        channels=channels,
        business_info=business_info,
        capabilities=capabilities,
        personality=personality,
        draft_step=row.draft_step,
        draft_summary=list(row.draft_summary or []),
        workflow_draft=dict(row.workflow_draft or {}),
        missing_items=missing,
        is_complete_for_testing=len(missing) == 0,
        revision=row.revision,
        active_version_id=row.active_version_id,
        is_demo=row.is_demo,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _get_automation_row(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> tuple[Automation, str]:
    workspace, membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    row = db.scalar(
        select(Automation).where(
            Automation.id == automation_id,
            Automation.workspace_id == workspace.id,
        )
    )
    if row is None:
        raise AppError(
            status_code=404,
            code="AUTOMATION_NOT_FOUND",
            message="We couldn't find that automation in this workspace.",
        )
    return row, membership.role


def list_workspace_automations(
    db: Session, *, user: User, workspace_id: uuid.UUID
) -> list[AutomationResponse]:
    workspace, _membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    rows = db.scalars(
        select(Automation)
        .where(Automation.workspace_id == workspace.id)
        .order_by(Automation.updated_at.desc())
    ).all()
    return [_to_response(row) for row in rows]


def create_automation(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    payload: CreateAutomationRequest,
) -> AutomationResponse:
    workspace, membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    if membership.role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers can read automations, but cannot create new ones.",
        )

    template = get_template(payload.template_key) or get_template("custom")
    assert template is not None

    goal: GoalKey = payload.goal or template.goal
    channels: list[ChannelKey] = list(
        dict.fromkeys(
            payload.channels if payload.channels is not None else template.default_channels
        )
    )
    capabilities: list[CapabilityKey] = list(
        dict.fromkeys(
            payload.capabilities
            if payload.capabilities is not None
            else template.default_capabilities
        )
    )
    personality = payload.personality or template.default_personality
    business_info = payload.business_info or BusinessInfoSchema(
        business_name=workspace.name,
        business_description=workspace.description or "",
        website_url=workspace.website_url or "",
    )

    summary = build_plain_summary(
        channels=channels,
        capabilities=capabilities,
        business_info=business_info,
        personality=personality,
    )
    workflow_draft = build_default_workflow_dict(
        workflow_id=f"wf_{uuid.uuid4().hex[:10]}",
        name=payload.name,
        description=payload.description or template.short_description,
        channels=channels,
        capabilities=capabilities,
        personality=personality,
        business_name=business_info.business_name,
    )

    row = Automation(
        workspace_id=workspace.id,
        created_by_user_id=user.id,
        name=payload.name,
        description=payload.description or template.short_description,
        template_key=template.key,
        goal=goal,
        mode=payload.mode,
        status="draft",
        creation_mode=payload.creation_mode,
        channels=channels,
        business_info=business_info.model_dump(),
        capabilities=capabilities,
        personality=personality.model_dump(),
        draft_step=payload.draft_step,
        draft_summary=summary,
        workflow_draft=workflow_draft,
        revision=1,
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        action="automation.created",
        entity_type="automation",
        entity_id=str(row.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        summary=f'Created automation draft "{row.name}"',
        metadata={"template_key": row.template_key, "creation_mode": row.creation_mode},
    )
    db.commit()
    db.refresh(row)
    return _to_response(row)


def get_automation(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> AutomationResponse:
    row, _role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    return _to_response(row)


def update_automation(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    automation_id: uuid.UUID,
    payload: UpdateAutomationRequest,
) -> AutomationResponse:
    row, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers cannot edit automations in this workspace.",
        )

    fields = payload.model_fields_set
    if "name" in fields and payload.name is not None:
        row.name = payload.name
    if "description" in fields:
        row.description = payload.description
    if "template_key" in fields and payload.template_key is not None:
        tpl = get_template(payload.template_key)
        if tpl is None:
            raise AppError(
                status_code=400,
                code="INVALID_TEMPLATE",
                message="Please choose a valid automation template.",
            )
        row.template_key = tpl.key
    if "goal" in fields and payload.goal is not None:
        row.goal = payload.goal
    if "mode" in fields and payload.mode is not None:
        row.mode = payload.mode
    if "channels" in fields and payload.channels is not None:
        row.channels = list(dict.fromkeys(payload.channels))
    if "business_info" in fields and payload.business_info is not None:
        row.business_info = payload.business_info.model_dump()
    if "capabilities" in fields and payload.capabilities is not None:
        row.capabilities = list(dict.fromkeys(payload.capabilities))
    if "personality" in fields and payload.personality is not None:
        row.personality = payload.personality.model_dump()
    if "draft_step" in fields and payload.draft_step is not None:
        row.draft_step = payload.draft_step

    channels: list[ChannelKey] = list(row.channels or [])
    capabilities: list[CapabilityKey] = list(row.capabilities or [])
    business_info = BusinessInfoSchema.model_validate(row.business_info or {})
    personality = PersonalitySchema.model_validate(row.personality or {})

    row.draft_summary = build_plain_summary(
        channels=channels,
        capabilities=capabilities,
        business_info=business_info,
        personality=personality,
    )
    row.workflow_draft = build_default_workflow_dict(
        workflow_id=str(row.workflow_draft.get("id") or f"wf_{row.id.hex[:10]}"),
        name=row.name,
        description=row.description or "",
        channels=channels,
        capabilities=capabilities,
        personality=personality,
        business_name=business_info.business_name,
    )
    row.revision += 1

    missing = validate_draft_completeness(
        channels=channels,
        business_info=business_info,
        capabilities=capabilities,
    )
    if payload.mark_ready_for_testing is True:
        if missing:
            raise AppError(
                status_code=422,
                code="DRAFT_INCOMPLETE",
                message="Please finish the missing details before marking this draft ready.",
                details=[{"field": "draft", "message": item} for item in missing],
            )
        row.status = "ready_for_testing"
    elif payload.mark_ready_for_testing is False or (missing and row.status == "ready_for_testing"):
        row.status = "draft"

    record_audit_event(
        db,
        action="automation.updated",
        entity_type="automation",
        entity_id=str(row.id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        summary=f'Saved draft "{row.name}" (step {row.draft_step})',
        metadata={"revision": row.revision, "status": row.status},
    )
    db.commit()
    db.refresh(row)
    return _to_response(row)


def duplicate_automation(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> AutomationResponse:
    original, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role == "viewer":
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Viewers cannot duplicate automations in this workspace.",
        )

    copy_name = f"Copy of {original.name}"[:120]
    copy_workflow: dict[str, Any] = dict(original.workflow_draft or {})
    copy_workflow["id"] = f"wf_{uuid.uuid4().hex[:10]}"
    copy_workflow["name"] = copy_name

    copy = Automation(
        workspace_id=original.workspace_id,
        created_by_user_id=user.id,
        name=copy_name,
        description=original.description,
        template_key=original.template_key,
        goal=original.goal,
        mode=original.mode,
        status="draft",
        creation_mode=original.creation_mode,
        channels=list(original.channels or []),
        business_info=dict(original.business_info or {}),
        capabilities=list(original.capabilities or []),
        personality=dict(original.personality or {}),
        draft_step=original.draft_step,
        draft_summary=list(original.draft_summary or []),
        workflow_draft=copy_workflow,
        revision=1,
    )
    db.add(copy)
    db.flush()

    record_audit_event(
        db,
        action="automation.duplicated",
        entity_type="automation",
        entity_id=str(copy.id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        summary=f'Duplicated "{original.name}" as "{copy.name}"',
    )
    db.commit()
    db.refresh(copy)
    return _to_response(copy)


def delete_automation(
    db: Session, *, user: User, workspace_id: uuid.UUID, automation_id: uuid.UUID
) -> str:
    row, role = _get_automation_row(
        db, user=user, workspace_id=workspace_id, automation_id=automation_id
    )
    if role not in {"owner", "admin"}:
        raise AppError(
            status_code=403,
            code="INSUFFICIENT_ROLE",
            message="Only a workspace owner or admin can delete automations.",
        )

    deleted_name = row.name
    record_audit_event(
        db,
        action="automation.deleted",
        entity_type="automation",
        entity_id=str(row.id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        summary=f'Deleted automation draft "{deleted_name}"',
    )
    db.delete(row)
    db.commit()
    return deleted_name


def update_onboarding_state(db: Session, *, user: User, action: str) -> User:
    now = datetime.now(UTC)
    if action == "complete":
        user.onboarding_completed_at = now
        summary = "Completed beginner onboarding checklist"
    elif action == "dismiss":
        user.onboarding_dismissed_at = now
        summary = "Dismissed beginner onboarding checklist"
    else:
        user.onboarding_completed_at = None
        user.onboarding_dismissed_at = None
        summary = "Reset beginner onboarding checklist"

    record_audit_event(
        db,
        action="onboarding.updated",
        entity_type="user",
        entity_id=str(user.id),
        actor_user_id=user.id,
        summary=summary,
        metadata={"action": action},
    )
    db.commit()
    db.refresh(user)
    return user


# --- Mode B: Deterministic template/rule matcher (honest fallback when Local AI is offline) ---

_TEMPLATE_RULES: list[tuple[str, list[str]]] = [
    (
        "order_collection",
        ["order", "orders", "checkout", "buy", "purchase", "cart", "অর্ডার", "কিনতে"],
    ),
    (
        "appointment_booking",
        ["appointment", "book", "booking", "schedule", "slot", "অ্যাপয়েন্টমেন্ট", "বুকিং"],
    ),
    ("email_assistant", ["email", "emails", "inbox", "mail", "ইমেইল"]),
    (
        "social_media_reply",
        ["social", "facebook", "fb", "instagram", "insta", "dm", "comment", "ফেসবুক", "ইনস্টাগ্রাম"],
    ),
    ("customer_feedback", ["feedback", "review", "rating", "survey", "মতামত", "রিভিউ"]),
    (
        "product_recommendation",
        ["recommend", "recommendation", "suggest", "compare", "সাজেস্ট", "পরামর্শ"],
    ),
    ("lead_generation", ["lead", "leads", "quote", "contact", "prospect", "লিড"]),
    ("faq_assistant", ["faq", "faqs", "frequently", "hours", "policy", "প্রশ্ন"]),
    ("sales_assistant", ["sell", "sales", "price", "pricing", "shop", "store", "দাম", "বিক্রি"]),
    ("website_chatbot", ["chatbot", "widget", "website chat", "ওয়েবসাইট"]),
    ("customer_support", ["support", "help", "customer", "complaint", "issue", "সাপোর্ট", "সাহায্য"]),
]

_CHANNEL_KEYWORDS: dict[ChannelKey, list[str]] = {
    "website": ["website", "site", "web", "ওয়েবসাইট"],
    "messenger": ["facebook", "messenger", "fb", "ফেসবুক", "মেসেঞ্জার"],
    "instagram": ["instagram", "insta", "ig", "dm", "ইনস্টাগ্রাম"],
    "whatsapp": ["whatsapp", "wa", "হোয়াটসঅ্যাপ"],
    "email": ["email", "mail", "inbox", "gmail", "ইমেইল"],
}

_CAPABILITY_KEYWORDS: dict[CapabilityKey, list[str]] = {
    "answer_questions": ["question", "faq", "answer", "help", "প্রশ্ন", "উত্তর"],
    "explain_products": ["product", "service", "explain", "menu", "catalog", "পণ্য"],
    "recommend_products": ["recommend", "suggest", "compare", "সাজেস্ট"],
    "collect_customer_details": ["detail", "phone", "address", "name", "contact", "তথ্য", "নম্বর"],
    "create_orders": ["order", "buy", "checkout", "অর্ডার"],
    "capture_leads": ["lead", "quote", "inquiry", "লিড"],
    "check_order_status": ["track", "status", "where is my order"],
    "notify_human": ["notify", "alert", "human", "team", "owner"],
    "escalate_complaints": ["complaint", "angry", "refund", "escalate", "অভিযোগ"],
}


def describe_automation_draft(
    db: Session,
    *,
    user: User,
    workspace_id: uuid.UUID,
    payload: DescribeAutomationRequest,
) -> DescribeAutomationResponse:
    workspace, _membership = _get_membership_and_workspace(db, user=user, workspace_id=workspace_id)
    text = payload.description.lower()

    best_key = "custom"
    best_score = 0
    for tpl_key, keywords in _TEMPLATE_RULES:
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_key = tpl_key

    matched = get_template(best_key) or get_template("custom")
    assert matched is not None

    detected_channels: list[ChannelKey] = [
        ch for ch, words in _CHANNEL_KEYWORDS.items() if any(w in text for w in words)
    ]
    channels: list[ChannelKey] = (
        detected_channels if detected_channels else list(matched.default_channels)
    )

    detected_caps: list[CapabilityKey] = [
        cap for cap, words in _CAPABILITY_KEYWORDS.items() if any(w in text for w in words)
    ]
    capabilities: list[CapabilityKey] = list(
        dict.fromkeys(detected_caps + list(matched.default_capabilities))
    )[:6]

    has_bangla = any("\u0980" <= ch <= "\u09ff" for ch in payload.description)
    lang: LanguageCode = (
        "both"
        if (has_bangla and any("a" <= ch <= "z" for ch in text))
        else "bn"
        if has_bangla
        else payload.preferred_language
    )
    personality = PersonalitySchema(
        tone=matched.default_personality.tone,
        language=lang,
        response_length=matched.default_personality.response_length,
        instructions=matched.default_personality.instructions,
    )

    business_info = BusinessInfoSchema(
        business_name=workspace.name,
        business_description=workspace.description or "",
        website_url=workspace.website_url or "",
    )
    plain_summary = build_plain_summary(
        channels=channels,
        capabilities=capabilities,
        business_info=business_info,
        personality=personality,
    )

    missing_info: list[str] = []
    if not business_info.business_description:
        missing_info.append("Short business description (you'll add this in Step 3).")
    if any(c in capabilities for c in ("explain_products", "recommend_products", "create_orders")):
        missing_info.append("Your products/services and pricing list.")
    if "answer_questions" in capabilities:
        missing_info.append("Your top FAQs and business policies.")
    if not detected_channels:
        missing_info.append(
            "Confirm which channels to use (we suggested defaults from the matched template)."
        )

    confidence = "high" if best_score >= 2 else "medium" if best_score == 1 else "low"
    suggested_name = f"{workspace.name} — {matched.name.removeprefix('AI ')}"[:120]

    workflow_draft = build_default_workflow_dict(
        workflow_id=f"draft_{uuid.uuid4().hex[:10]}",
        name=suggested_name,
        description=payload.description.strip(),
        channels=channels,
        capabilities=capabilities,
        personality=personality,
        business_name=workspace.name,
    )

    # Keep honest capability disclosure
    _ = CAPABILITY_LABELS

    return DescribeAutomationResponse(
        engine_used="template_rule_matcher",
        ai_available=False,
        engine_note=(
            "Local AI (Ollama) is scheduled for Phase 6. This draft was generated honestly "
            "using MavroFlow's built-in rule & template matcher—no paid AI API was used."
        ),
        suggested_name=suggested_name,
        confidence=confidence,  # type: ignore[arg-type]
        matched_template=TemplateSummary(**matched.model_dump(exclude={"default_workflow"})),
        detected_goal=matched.goal,
        recommended_channels=channels,
        recommended_capabilities=capabilities,
        recommended_personality=personality,
        plain_summary=plain_summary,
        missing_information=missing_info,
        draft_ready=len(missing_info) == 0,
        workflow_draft=workflow_draft,
    )
