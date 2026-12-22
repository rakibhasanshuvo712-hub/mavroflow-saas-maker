"""Phase 2: automations table (with RLS) and user onboarding timestamps.

Revision ID: 0002_phase2_automations
Revises: 0001_phase1_foundation
Create Date: 2026-12-22
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_phase2_automations"
down_revision: str | None = "0001_phase1_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    json_type = postgresql.JSONB() if is_pg else sa.JSON()

    op.add_column(
        "users",
        sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("onboarding_dismissed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "automations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("template_key", sa.Text(), nullable=False, server_default="custom"),
        sa.Column("goal", sa.Text(), nullable=False, server_default="custom"),
        sa.Column("mode", sa.Text(), nullable=False, server_default="rule"),
        sa.Column("status", sa.Text(), nullable=False, server_default="draft"),
        sa.Column("creation_mode", sa.Text(), nullable=False, server_default="guided"),
        sa.Column("channels", json_type, nullable=False),
        sa.Column("business_info", json_type, nullable=False),
        sa.Column("capabilities", json_type, nullable=False),
        sa.Column("personality", json_type, nullable=False),
        sa.Column("draft_step", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("draft_summary", json_type, nullable=False),
        sa.Column("workflow_draft", json_type, nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "goal IN ('support', 'sales', 'leads', 'appointments', 'email', 'social', 'custom')",
            name=op.f("ck_automations_goal"),
        ),
        sa.CheckConstraint(
            "mode IN ('rule', 'local_ai', 'custom_ai')",
            name=op.f("ck_automations_mode"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'ready_for_testing', 'published', 'paused', 'error')",
            name=op.f("ck_automations_status"),
        ),
        sa.CheckConstraint(
            "creation_mode IN ('guided', 'describe', 'template')",
            name=op.f("ck_automations_creation_mode"),
        ),
        sa.CheckConstraint(
            "draft_step >= 1 AND draft_step <= 8",
            name=op.f("ck_automations_draft_step_range"),
        ),
        sa.CheckConstraint("revision >= 1", name=op.f("ck_automations_revision_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_automations_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_automations_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_automations")),
    )
    op.create_index("ix_automations_workspace_id", "automations", ["workspace_id"])
    op.create_index("ix_automations_created_by_user_id", "automations", ["created_by_user_id"])
    op.create_index(
        "ix_automations_workspace_updated_at", "automations", ["workspace_id", "updated_at"]
    )
    op.create_index(
        "ix_automations_workspace_status", "automations", ["workspace_id", "status"]
    )

    if is_pg:
        op.execute("ALTER TABLE automations ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE automations FORCE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY automations_workspace_isolation ON automations
              FOR ALL
              USING (
                EXISTS (
                  SELECT 1 FROM workspace_members wm
                  WHERE wm.workspace_id = automations.workspace_id
                    AND wm.user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
                )
              )
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS automations_workspace_isolation ON automations")

    op.drop_index("ix_automations_workspace_status", table_name="automations")
    op.drop_index("ix_automations_workspace_updated_at", table_name="automations")
    op.drop_index("ix_automations_created_by_user_id", table_name="automations")
    op.drop_index("ix_automations_workspace_id", table_name="automations")
    op.drop_table("automations")

    op.drop_column("users", "onboarding_dismissed_at")
    op.drop_column("users", "onboarding_completed_at")
