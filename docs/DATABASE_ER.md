# MavroFlow — Database ER Diagram & Schema Standards

## 1. PostgreSQL Best Practices Applied

All table designs follow modern PostgreSQL best practices:
- **Primary keys:** Time-ordered **UUIDv7** (`uuid` in PostgreSQL, `CHAR(36)`-equivalent SQLAlchemy `Uuid` in SQLite fallback) generated in the application layer (RFC 9562). Prevents ID enumeration across tenants *and* avoids B-tree random-insert fragmentation.
- **Timestamps:** Always `timestamptz` (UTC timezone-aware), `created_at` and `updated_at` defaults everywhere.
- **Strings:** `text` (with `CHECK` constraints for enums/bounded codes instead of arbitrary `varchar(n)` lengths).
- **Money:** `numeric(12, 2)` — never floating-point.
- **JSON:** `jsonb` in PostgreSQL (GIN-indexed selectively where queried), portable `JSON` in SQLite dev/tests.
- **Foreign keys:** Every FK column receives an explicit index for fast `JOIN`s and `ON DELETE CASCADE` checks.
- **Tenant scoping:** All business-domain tables include `workspace_id` with leading composite indexes `(workspace_id, created_at desc)` or `(workspace_id, status)`.
- **Row-Level Security (RLS):** Tenant-scoped tables enable and force RLS on PostgreSQL, referencing session variables (`app.current_user_id`, `app.current_workspace_id`).

## 2. Entity-Relationship Diagram

Tables marked **`[P1]`**–**`[P4]`** are implemented (Alembic migrations `0001`–`0003`). Remaining tables are planned for Phases 5–9.

```mermaid
erDiagram
    users ||--o{ refresh_sessions : "owns"
    users ||--o{ workspace_members : "joins"
    workspaces ||--o{ workspace_members : "has"
    workspaces ||--o{ audit_logs : "records"
    users ||--o{ audit_logs : "acts_in"

    workspaces ||--o{ automations : "owns [P2]"
    automations ||--o{ automation_versions : "versions [P3]"
    automations ||--o{ workflow_runs : "executes [P3]"
    workflow_runs ||--o{ workflow_step_logs : "logs [P3]"

    workspaces ||--o{ knowledge_sources : "uploads [P6]"
    knowledge_sources ||--o{ knowledge_chunks : "splits_into [P6]"

    workspaces ||--o{ integrations : "connects [P7-P8]"
    workspaces ||--o{ widgets : "publishes [P5]"
    workspaces ||--o{ conversations : "hosts [P5-P8]"
    conversations ||--o{ messages : "contains [P5-P8]"
    workspaces ||--o{ leads : "captures [P3+]"
    workspaces ||--o{ orders : "collects [P3+]"
    workspaces ||--o{ ai_provider_configs : "configures [P6]"
    workspaces ||--o{ usage_events : "meters [P9]"

    users {
        uuid id PK "[P1]"
        text email UK "[P1] lowercase unique"
        text password_hash "[P1] Argon2id"
        text full_name "[P1]"
        text preferred_language "[P1] en|bn|both"
        text theme_preference "[P1] system|light|dark"
        boolean is_platform_admin "[P1]"
        boolean is_active "[P1]"
        timestamptz email_verified_at "[P1]"
        timestamptz created_at "[P1]"
        timestamptz updated_at "[P1]"
    }

    refresh_sessions {
        uuid id PK "[P1]"
        uuid user_id FK "[P1]"
        text token_hash UK "[P1] SHA-256"
        uuid family_id "[P1] rotation detection"
        timestamptz expires_at "[P1]"
        timestamptz revoked_at "[P1]"
        text user_agent "[P1]"
        timestamptz created_at "[P1]"
    }

    workspaces {
        uuid id PK "[P1]"
        text name "[P1]"
        text slug UK "[P1]"
        text business_category "[P1]"
        text description "[P1]"
        text default_language "[P1] en|bn|both"
        text timezone "[P1] IANA tz"
        text website_url "[P1]"
        boolean is_demo "[P1] explicit demo flag"
        uuid created_by_user_id FK "[P1]"
        timestamptz created_at "[P1]"
        timestamptz updated_at "[P1]"
    }

    workspace_members {
        uuid id PK "[P1]"
        uuid workspace_id FK "[P1]"
        uuid user_id FK "[P1]"
        text role "[P1] owner|admin|member|viewer"
        timestamptz created_at "[P1]"
        timestamptz updated_at "[P1]"
    }

    audit_logs {
        uuid id PK "[P1]"
        uuid workspace_id FK "[P1] nullable for auth events"
        uuid actor_user_id FK "[P1]"
        text action "[P1] e.g. workspace.created"
        text entity_type "[P1]"
        text entity_id "[P1]"
        text summary "[P1] plain-language summary"
        jsonb metadata "[P1] sanitized non-secret"
        timestamptz created_at "[P1]"
    }

    automations {
        uuid id PK "[P2]"
        uuid workspace_id FK
        text name
        text template_key
        text goal
        text mode "rule|local_ai|custom_ai"
        text status "draft|published|paused|error"
        uuid active_version_id FK
        jsonb draft_config
        timestamptz created_at
        timestamptz updated_at
    }

    automation_versions {
        uuid id PK "[P3]"
        uuid workspace_id FK
        uuid automation_id FK
        int version_number
        jsonb workflow_json
        text change_summary
        uuid published_by_user_id FK
        timestamptz created_at
    }

    workflow_runs {
        uuid id PK "[P3]"
        uuid workspace_id FK
        uuid automation_id FK
        uuid version_id FK
        text dedupe_key UK
        text trigger_type
        text status "queued|running|completed|failed|escalated|timed_out"
        int step_count
        boolean is_simulation
        timestamptz started_at
        timestamptz finished_at
    }

    workflow_step_logs {
        uuid id PK "[P3]"
        uuid workspace_id FK
        uuid run_id FK
        text node_id
        text node_type
        int attempt
        text status "ok|retry|failed|skipped"
        text plain_explanation
        jsonb input_summary
        jsonb output_summary
        int duration_ms
        timestamptz created_at
    }

    knowledge_sources {
        uuid id PK "[P6]"
        uuid workspace_id FK
        text source_type "manual|website|pdf|csv|xlsx"
        text title
        text status "pending|indexed|failed"
        text content_hash
        jsonb metadata
        timestamptz created_at
    }

    knowledge_chunks {
        uuid id PK "[P6]"
        uuid workspace_id FK
        uuid source_id FK
        text content
        vector embedding "pgvector dimension per model"
        int token_count
        timestamptz created_at
    }

    integrations {
        uuid id PK "[P7-P8]"
        uuid workspace_id FK
        text provider "website|messenger|instagram|whatsapp|email"
        text status "disconnected|connected|error|simulated"
        boolean is_simulated
        text encrypted_credentials
        jsonb granted_permissions
        timestamptz last_tested_at
        timestamptz created_at
    }

    widgets {
        uuid id PK "[P5]"
        uuid workspace_id FK
        uuid automation_id FK
        text public_widget_key UK
        text display_name
        text primary_color
        text welcome_message
        text position "bottom-right|bottom-left"
        text language "en|bn|both"
        jsonb allowed_domains
        boolean is_enabled
        timestamptz created_at
    }

    conversations {
        uuid id PK "[P5-P8]"
        uuid workspace_id FK
        uuid automation_id FK
        text channel
        text external_thread_id
        text customer_name
        text status "open|waiting_human|closed"
        jsonb state_context
        timestamptz last_message_at
    }

    messages {
        uuid id PK "[P5-P8]"
        uuid workspace_id FK
        uuid conversation_id FK
        text direction "inbound|outbound|system"
        text sender_type "customer|agent|human|rule"
        text body
        jsonb metadata
        timestamptz created_at
    }

    leads {
        uuid id PK "[P3+]"
        uuid workspace_id FK
        uuid conversation_id FK
        text full_name
        text email
        text phone
        text status "new|contacted|qualified|archived"
        jsonb custom_fields
        timestamptz created_at
    }

    orders {
        uuid id PK "[P3+]"
        uuid workspace_id FK
        uuid conversation_id FK
        text order_code UK
        text customer_name
        text customer_contact
        jsonb line_items
        numeric total_amount "numeric(12,2)"
        text currency
        text status "pending|confirmed|cancelled|fulfilled"
        timestamptz created_at
    }

    ai_provider_configs {
        uuid id PK "[P6]"
        uuid workspace_id FK
        text provider_type "ollama|openai_compatible|anthropic|google"
        text base_url
        text default_model
        text encrypted_api_key
        boolean external_consent_granted
        timestamptz created_at
    }

    usage_events {
        uuid id PK "[P9]"
        uuid workspace_id FK
        text event_type "run_executed|ai_tokens|message_sent|kb_indexed"
        bigint quantity
        jsonb metadata
        timestamptz recorded_at
    }
```

## 3. Phase 1 Indexes & Constraints

| Table | Constraints & Indexes |
| --- | --- |
| `users` | PK `id`; UNIQUE `email`; CHECK `preferred_language IN ('en', 'bn', 'both')`; CHECK `theme_preference IN ('system', 'light', 'dark')`. |
| `refresh_sessions` | PK `id`; UNIQUE `token_hash`; FK `user_id -> users(id) ON DELETE CASCADE`; INDEX `(user_id)`, `(family_id)`, `(expires_at)`. |
| `workspaces` | PK `id`; UNIQUE `slug`; FK `created_by_user_id -> users(id) ON DELETE SET NULL`; INDEX `(created_by_user_id)`; CHECK `default_language IN ('en', 'bn', 'both')`. |
| `workspace_members` | PK `id`; UNIQUE `(workspace_id, user_id)`; FK `workspace_id -> workspaces(id) ON DELETE CASCADE`; FK `user_id -> users(id) ON DELETE CASCADE`; INDEX `(user_id)`, `(workspace_id)`; CHECK `role IN ('owner', 'admin', 'member', 'viewer')`. |
| `audit_logs` | PK `id`; FK `workspace_id -> workspaces(id) ON DELETE CASCADE`; FK `actor_user_id -> users(id) ON DELETE SET NULL`; INDEX `(workspace_id, created_at DESC)`, `(actor_user_id, created_at DESC)`. |

## 4. PostgreSQL Row-Level Security (RLS) Policy Template

Applied automatically by Alembic migrations when running on PostgreSQL:

```sql
ALTER TABLE workspace_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace_members FORCE ROW LEVEL SECURITY;

CREATE POLICY workspace_members_isolation ON workspace_members
  FOR ALL
  USING (
    user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
    OR workspace_id = nullif(current_setting('app.current_workspace_id', true), '')::uuid
  );

ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces FORCE ROW LEVEL SECURITY;

CREATE POLICY workspaces_member_access ON workspaces
  FOR ALL
  USING (
    EXISTS (
      SELECT 1 FROM workspace_members wm
      WHERE wm.workspace_id = workspaces.id
        AND wm.user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
    )
    OR created_by_user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
  );

ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;

CREATE POLICY audit_logs_isolation ON audit_logs
  FOR ALL
  USING (
    (workspace_id IS NOT NULL AND EXISTS (
      SELECT 1 FROM workspace_members wm
      WHERE wm.workspace_id = audit_logs.workspace_id
        AND wm.user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
    ))
    OR actor_user_id = nullif(current_setting('app.current_user_id', true), '')::uuid
  );
```
> **Note:** In Phase 1 production deployments, the database role used by FastAPI should be a non-superuser role (`mavroflow_app`) so PostgreSQL RLS policies cannot be inadvertently bypassed. Application code *always* filters by authenticated `user_id` and `workspace_id` in addition to RLS.
