"""Workspace and audit activity schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlparse
from zoneinfo import available_timezones

from pydantic import BaseModel, Field, field_validator

from app.schemas.auth import LanguageCode

WorkspaceRole = Literal["owner", "admin", "member", "viewer"]

_COMMON_TIMEZONES = {
    "UTC",
    "Asia/Dhaka",
    "Asia/Kolkata",
    "Asia/Singapore",
    "Asia/Dubai",
    "Europe/London",
    "Europe/Berlin",
    "America/New_York",
    "America/Chicago",
    "America/Denver",
    "America/Los_Angeles",
    "Australia/Sydney",
}
_VALID_TIMEZONES = available_timezones() | _COMMON_TIMEZONES


def _clean_optional_text(value: str | None, *, max_length: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValueError(f"Please keep this under {max_length} characters.")
    return cleaned


def _validate_website_url(value: str | None) -> str | None:
    cleaned = _clean_optional_text(value, max_length=300)
    if cleaned is None:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Please enter a valid website link starting with https:// or http://.")
    return cleaned


def _validate_timezone(value: str) -> str:
    cleaned = value.strip()
    if cleaned not in _VALID_TIMEZONES:
        raise ValueError("Please select a valid timezone (for example, UTC or Asia/Dhaka).")
    return cleaned


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    business_category: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=600)
    default_language: LanguageCode = "en"
    timezone: str = "UTC"
    website_url: str | None = Field(default=None, max_length=300)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please give your business workspace a name (at least 2 characters).")
        return cleaned

    @field_validator("business_category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        return _clean_optional_text(value, max_length=80)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return _clean_optional_text(value, max_length=600)

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, value: str) -> str:
        return _validate_timezone(value)

    @field_validator("website_url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        return _validate_website_url(value)


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    business_category: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=600)
    default_language: LanguageCode | None = None
    timezone: str | None = None
    website_url: str | None = Field(default=None, max_length=300)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please give your business workspace a name (at least 2 characters).")
        return cleaned

    @field_validator("business_category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        return _clean_optional_text(value, max_length=80)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return _clean_optional_text(value, max_length=600)

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_timezone(value)

    @field_validator("website_url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        return _validate_website_url(value)


class DeleteWorkspaceRequest(BaseModel):
    confirm_name: str = Field(min_length=1, max_length=100)


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    business_category: str | None
    description: str | None
    default_language: LanguageCode
    timezone: str
    website_url: str | None
    is_demo: bool
    role: WorkspaceRole
    member_count: int
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID | None
    actor_user_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: str | None
    summary: str
    metadata: dict[str, Any]
    created_at: datetime


class ActivityListResponse(BaseModel):
    items: list[AuditLogResponse]
    total: int
    limit: int
    offset: int
