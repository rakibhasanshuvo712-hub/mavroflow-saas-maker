"""Phase 3 & 4: execution engine tables (with FORCE RLS) and active_version_id on automations.

Revision ID: 0003_phase3_execution_engine
Revises: 0002_phase2_automations
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_phase3_execution_engine"
down_revision: str | None = "0002_phase2_automations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_RLS_TABLES = (
    "automation_versions",
    "workflow_runs",
    "workflow_step_logs",
    "leads",
    "orders",
)


def _enable_workspace_rls(table_name: str) -> None:
    op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table_name} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {table_name}_workspace_isolation ON {table_name}
          FOR ALL
          USING (
            EXISTS (
              SELECT 1 FROM workspace_members wm
              WHERE wm.workspace_id = {table_name}.workspace_id
                AND wm.user_id = (SELECT nullif(current_setting('app.current_user_id', true), '')::uuid)
            )
          )
          WITH CHECK (
            EXISTS (
              SELECT 1 FROM workspace_members wm
              WHERE wm.workspace_id = {table_name}.workspace_id
                AND wm.user_id = (SELECT nullif(current_setting('app.current_user_id', true), '')::uuid)
            )
          )
        """
    )


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    json_type = postgresql.JSONB() if is_pg else sa.JSON()

    op.create_table(
        "automation_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("automation_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("workflow_json", json_type, nullable=False),
        sa.Column("change_summary", sa.Text(), nullable=False, server_default="Initial version"),
        sa.Column("published_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("is_live_published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "version_number >= 1", name=op.f("ck_automation_versions_version_number_positive")
        ),
        sa.ForeignKeyConstraint(
            ["automation_id"],
            ["automations.id"],
            name=op.f("fk_automation_versions_automation_id_automations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["published_by_user_id"],
            ["users.id"],
            name=op.f("fk_automation_versions_published_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_automation_versions_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_automation_versions")),
        sa.UniqueConstraint(
            "automation_id",
            "version_number",
            name="uq_automation_versions_automation_version",
        ),
    )
    op.create_index("ix_automation_versions_workspace_id", "automation_versions", ["workspace_id"])
    op.create_index(
        "ix_automation_versions_automation_id", "automation_versions", ["automation_id"]
    )
    op.create_index(
        "ix_automation_versions_published_by_user_id",
        "automation_versions",
        ["published_by_user_id"],
    )
    op.create_index(
        "ix_automation_versions_workspace_created_at",
        "automation_versions",
        ["workspace_id", "created_at"],
    )

    op.create_table(
        "workflow_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("automation_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=True),
        sa.Column("dedupe_key", sa.Text(), nullable=True),
        sa.Column("trigger_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="running"),
        sa.Column("step_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_simulation", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("input_payload", json_type, nullable=False),
        sa.Column("output_payload", json_type, nullable=False),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed', 'escalated', 'timed_out')",
            name=op.f("ck_workflow_runs_status"),
        ),
        sa.CheckConstraint(
            "step_count >= 0", name=op.f("ck_workflow_runs_step_count_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["automation_id"],
            ["automations.id"],
            name=op.f("fk_workflow_runs_automation_id_automations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["automation_versions.id"],
            name=op.f("fk_workflow_runs_version_id_automation_versions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_workflow_runs_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_runs")),
        sa.UniqueConstraint(
            "workspace_id",
            "dedupe_key",
            name="uq_workflow_runs_workspace_dedupe_key",
        ),
    )
    op.create_index("ix_workflow_runs_workspace_id", "workflow_runs", ["workspace_id"])
    op.create_index("ix_workflow_runs_automation_id", "workflow_runs", ["automation_id"])
    op.create_index("ix_workflow_runs_version_id", "workflow_runs", ["version_id"])
    op.create_index(
        "ix_workflow_runs_workspace_started_at", "workflow_runs", ["workspace_id", "started_at"]
    )
    op.create_index(
        "ix_workflow_runs_automation_started_at", "workflow_runs", ["automation_id", "started_at"]
    )

    op.create_table(
        "workflow_step_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("node_id", sa.Text(), nullable=False),
        sa.Column("node_type", sa.Text(), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.Text(), nullable=False, server_default="ok"),
        sa.Column("plain_explanation", sa.Text(), nullable=False),
        sa.Column("input_summary", json_type, nullable=False),
        sa.Column("output_summary", json_type, nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('ok', 'retry', 'failed', 'skipped')",
            name=op.f("ck_workflow_step_logs_status"),
        ),
        sa.CheckConstraint("attempt >= 1", name=op.f("ck_workflow_step_logs_attempt_positive")),
        sa.CheckConstraint(
            "duration_ms >= 0", name=op.f("ck_workflow_step_logs_duration_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["workflow_runs.id"],
            name=op.f("fk_workflow_step_logs_run_id_workflow_runs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_workflow_step_logs_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_step_logs")),
    )
    op.create_index("ix_workflow_step_logs_workspace_id", "workflow_step_logs", ["workspace_id"])
    op.create_index("ix_workflow_step_logs_run_id", "workflow_step_logs", ["run_id"])
    op.create_index(
        "ix_workflow_step_logs_run_created_at", "workflow_step_logs", ["run_id", "created_at"]
    )

    op.create_table(
        "leads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("automation_id", sa.Uuid(), nullable=True),
        sa.Column("full_name", sa.Text(), nullable=False, server_default="Guest visitor"),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="new"),
        sa.Column("custom_fields", json_type, nullable=False),
        sa.Column("is_simulation", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('new', 'contacted', 'qualified', 'archived')",
            name=op.f("ck_leads_status"),
        ),
        sa.ForeignKeyConstraint(
            ["automation_id"],
            ["automations.id"],
            name=op.f("fk_leads_automation_id_automations"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_leads_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leads")),
    )
    op.create_index("ix_leads_workspace_id", "leads", ["workspace_id"])
    op.create_index("ix_leads_automation_id", "leads", ["automation_id"])
    op.create_index("ix_leads_workspace_created_at", "leads", ["workspace_id", "created_at"])

    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("automation_id", sa.Uuid(), nullable=True),
        sa.Column("order_code", sa.Text(), nullable=False),
        sa.Column("customer_name", sa.Text(), nullable=False, server_default="Guest customer"),
        sa.Column("customer_contact", sa.Text(), nullable=False, server_default=""),
        sa.Column("line_items", json_type, nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("currency", sa.Text(), nullable=False, server_default="BDT"),
        sa.Column("status", sa.Text(), nullable=False, server_default="pending"),
        sa.Column("is_simulation", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'fulfilled')",
            name=op.f("ck_orders_status"),
        ),
        sa.CheckConstraint(
            "total_amount >= 0", name=op.f("ck_orders_total_amount_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["automation_id"],
            ["automations.id"],
            name=op.f("fk_orders_automation_id_automations"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_orders_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_orders")),
        sa.UniqueConstraint("workspace_id", "order_code", name="uq_orders_workspace_order_code"),
    )
    op.create_index("ix_orders_workspace_id", "orders", ["workspace_id"])
    op.create_index("ix_orders_automation_id", "orders", ["automation_id"])
    op.create_index("ix_orders_workspace_created_at", "orders", ["workspace_id", "created_at"])

    if is_pg:
        op.add_column("automations", sa.Column("active_version_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(
            "fk_automations_active_version_id_automation_versions",
            "automations",
            "automation_versions",
            ["active_version_id"],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_index("ix_automations_active_version_id", "automations", ["active_version_id"])
        for tbl in _RLS_TABLES:
            _enable_workspace_rls(tbl)
    else:
        with op.batch_alter_table("automations") as batch_op:
            batch_op.add_column(sa.Column("active_version_id", sa.Uuid(), nullable=True))
            batch_op.create_foreign_key(
                "fk_automations_active_version_id_automation_versions",
                "automation_versions",
                ["active_version_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch_op.create_index("ix_automations_active_version_id", ["active_version_id"])


def downgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        for tbl in reversed(_RLS_TABLES):
            op.execute(f"DROP POLICY IF EXISTS {tbl}_workspace_isolation ON {tbl}")
            op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY")
        op.drop_index("ix_automations_active_version_id", table_name="automations")
        op.drop_constraint(
            "fk_automations_active_version_id_automation_versions",
            "automations",
            type_="foreignkey",
        )
        op.drop_column("automations", "active_version_id")
    else:
        with op.batch_alter_table("automations") as batch_op:
            batch_op.drop_index("ix_automations_active_version_id")
            batch_op.drop_constraint(
                "fk_automations_active_version_id_automation_versions",
                type_="foreignkey",
            )
            batch_op.drop_column("active_version_id")

    op.drop_index("ix_orders_workspace_created_at", table_name="orders")
    op.drop_index("ix_orders_automation_id", table_name="orders")
    op.drop_index("ix_orders_workspace_id", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_leads_workspace_created_at", table_name="leads")
    op.drop_index("ix_leads_automation_id", table_name="leads")
    op.drop_index("ix_leads_workspace_id", table_name="leads")
    op.drop_table("leads")

    op.drop_index("ix_workflow_step_logs_run_created_at", table_name="workflow_step_logs")
    op.drop_index("ix_workflow_step_logs_run_id", table_name="workflow_step_logs")
    op.drop_index("ix_workflow_step_logs_workspace_id", table_name="workflow_step_logs")
    op.drop_table("workflow_step_logs")

    op.drop_index("ix_workflow_runs_automation_started_at", table_name="workflow_runs")
    op.drop_index("ix_workflow_runs_workspace_started_at", table_name="workflow_runs")
    op.drop_index("ix_workflow_runs_version_id", table_name="workflow_runs")
    op.drop_index("ix_workflow_runs_automation_id", table_name="workflow_runs")
    op.drop_index("ix_workflow_runs_workspace_id", table_name="workflow_runs")
    op.drop_table("workflow_runs")

    op.drop_index("ix_automation_versions_workspace_created_at", table_name="automation_versions")
    op.drop_index("ix_automation_versions_published_by_user_id", table_name="automation_versions")
    op.drop_index("ix_automation_versions_automation_id", table_name="automation_versions")
    op.drop_index("ix_automation_versions_workspace_id", table_name="automation_versions")
    op.drop_table("automation_versions")
