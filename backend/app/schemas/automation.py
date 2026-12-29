"""Schemas for Phase 2 templates, Guided Builder drafts, and Mode B draft suggestions."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

from app.schemas.auth import LanguageCode

GoalKey = Literal["support", "sales", "leads", "appointments", "email", "social", "custom"]
ChannelKey = Literal["website", "messenger", "instagram", "whatsapp", "email"]
CapabilityKey = Literal[
    "answer_questions",
    "explain_products",
    "recommend_products",
    "collect_customer_details",
    "create_orders",
    "capture_leads",
    "check_order_status",
    "notify_human",
    "escalate_complaints",
]
ToneKey = Literal["friendly", "professional", "helpful", "casual"]
ResponseLengthKey = Literal["short", "balanced", "detailed"]
AutomationMode = Literal["rule", "local_ai", "custom_ai"]
AutomationStatus = Literal["draft", "ready_for_testing", "published", "paused", "error"]
CreationMode = Literal["guided", "describe", "template"]


class BusinessInfoSchema(BaseModel):
    business_name: str = Field(default="", max_length=120)
    business_description: str = Field(default="", max_length=1000)
    website_url: str = Field(default="", max_length=300)
    products_services: str = Field(default="", max_length=2000)
    pricing: str = Field(default="", max_length=1500)
    faqs: str = Field(default="", max_length=3000)
    policies: str = Field(default="", max_length=2000)
    contact_info: str = Field(default="", max_length=600)

    @field_validator("website_url")
    @classmethod
    def validate_website_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            return ""
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Please enter a website link starting with https:// or http://.")
        return cleaned


class PersonalitySchema(BaseModel):
    tone: ToneKey = "friendly"
    language: LanguageCode = "en"
    response_length: ResponseLengthKey = "balanced"
    instructions: str = Field(default="", max_length=2000)


class IntegrationRequirement(BaseModel):
    channel: ChannelKey
    label: str
    why_needed: str
    planned_phase: str
    connected: bool = False


class TemplateSummary(BaseModel):
    key: str
    name: str
    short_description: str
    category: str
    goal: GoalKey
    example_use_case: str
    recommended_mode: AutomationMode
    default_channels: list[ChannelKey]
    default_capabilities: list[CapabilityKey]
    default_personality: PersonalitySchema
    required_integrations: list[IntegrationRequirement]
    required_information: list[str]
    testing_examples: list[str]
    publishing_instructions: list[str]


class TemplateDetail(TemplateSummary):
    default_workflow: dict[str, Any]


class CreateAutomationRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=600)
    template_key: str = Field(default="custom", max_length=60)
    goal: GoalKey | None = None
    creation_mode: CreationMode = "guided"
    mode: AutomationMode = "rule"
    channels: list[ChannelKey] | None = None
    business_info: BusinessInfoSchema | None = None
    capabilities: list[CapabilityKey] | None = None
    personality: PersonalitySchema | None = None
    draft_step: int = Field(default=1, ge=1, le=8)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please give your automation a name (at least 2 characters).")
        return cleaned


class UpdateAutomationRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=600)
    template_key: str | None = Field(default=None, max_length=60)
    goal: GoalKey | None = None
    mode: AutomationMode | None = None
    channels: list[ChannelKey] | None = None
    business_info: BusinessInfoSchema | None = None
    capabilities: list[CapabilityKey] | None = None
    personality: PersonalitySchema | None = None
    draft_step: int | None = Field(default=None, ge=1, le=8)
    mark_ready_for_testing: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please give your automation a name (at least 2 characters).")
        return cleaned


class AutomationResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    template_key: str
    goal: GoalKey
    mode: AutomationMode
    status: AutomationStatus
    creation_mode: CreationMode
    channels: list[ChannelKey]
    business_info: BusinessInfoSchema
    capabilities: list[CapabilityKey]
    personality: PersonalitySchema
    draft_step: int
    draft_summary: list[str]
    workflow_draft: dict[str, Any]
    missing_items: list[str]
    is_complete_for_testing: bool
    revision: int
    active_version_id: uuid.UUID | None = None
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class DescribeAutomationRequest(BaseModel):
    description: str = Field(min_length=8, max_length=1500)
    preferred_language: LanguageCode = "en"


class DescribeAutomationResponse(BaseModel):
    engine_used: Literal["template_rule_matcher"]
    ai_available: bool
    engine_note: str
    suggested_name: str
    confidence: Literal["high", "medium", "low"]
    matched_template: TemplateSummary
    detected_goal: GoalKey
    recommended_channels: list[ChannelKey]
    recommended_capabilities: list[CapabilityKey]
    recommended_personality: PersonalitySchema
    plain_summary: list[str]
    missing_information: list[str]
    draft_ready: bool
    workflow_draft: dict[str, Any]
