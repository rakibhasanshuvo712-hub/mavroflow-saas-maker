"""Automation draft model (Phase 2: Guided Builder, Describe Mode, and Templates)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.ids import uuid7
from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Automation(Base):
    __tablename__ = "automations"
    __table_args__ = (
        CheckConstraint(
            "goal IN ('support', 'sales', 'leads', 'appointments', 'email', 'social', 'custom')",
            name="goal",
        ),
        CheckConstraint(
            "mode IN ('rule', 'local_ai', 'custom_ai')",
            name="mode",
        ),
        CheckConstraint(
            "status IN ('draft', 'ready_for_testing', 'published', 'paused', 'error')",
            name="status",
        ),
        CheckConstraint(
            "creation_mode IN ('guided', 'describe', 'template')",
            name="creation_mode",
        ),
        CheckConstraint("draft_step >= 1 AND draft_step <= 8", name="draft_step_range"),
        CheckConstraint("revision >= 1", name="revision_positive"),
        Index("ix_automations_workspace_id", "workspace_id"),
        Index("ix_automations_created_by_user_id", "created_by_user_id"),
        Index("ix_automations_workspace_updated_at", "workspace_id", "updated_at"),
        Index("ix_automations_workspace_status", "workspace_id", "status"),
        Index("ix_automations_active_version_id", "active_version_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid7)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    template_key: Mapped[str] = mapped_column(Text, nullable=False, default="custom")
    goal: Mapped[str] = mapped_column(Text, nullable=False, default="custom")
    mode: Mapped[str] = mapped_column(Text, nullable=False, default="rule")
    status: Mapped[str] = mapped_column(Text, nullable=False, default="draft")
    creation_mode: Mapped[str] = mapped_column(Text, nullable=False, default="guided")
    channels: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    business_info: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    capabilities: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    personality: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    draft_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    draft_summary: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    workflow_draft: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    active_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey(
            "automation_versions.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_automations_active_version_id_automation_versions",
        ),
        nullable=True,
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
